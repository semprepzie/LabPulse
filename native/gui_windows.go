package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"net/url"
	"os"
	"path/filepath"
	"runtime"
	"sort"
	"strings"
	"sync/atomic"
	"time"
	"unicode/utf8"

	"github.com/lxn/walk"
	. "github.com/lxn/walk/declarative"
	"golang.org/x/sys/windows"
	"golang.org/x/sys/windows/registry"
)

func main() {
	runtime.LockOSThread()
	if err := launch(); err != nil {
		walk.MsgBox(nil, "LabPulse Student", err.Error(), walk.MsgBoxIconError)
	}
}

func register(root, server, code, certificate string) (config, error) {
	var c config
	u, err := url.Parse(server)
	if err != nil || u.Scheme != "https" || u.Hostname() == "" || u.User != nil || u.Path != "" || u.RawQuery != "" || u.Fragment != "" {
		return c, errors.New("Enter the HTTPS dashboard address without /join")
	}
	if code == "" {
		return c, errors.New("Enter a one-use code from your instructor")
	}
	path := filepath.Join(root, "installation")
	id, e := os.ReadFile(path)
	if os.IsNotExist(e) {
		id = []byte(randomID())
		e = os.WriteFile(path, id, 0600)
	}
	if e != nil {
		return c, e
	}
	c.Server = server
	c.Certificate = certificate
	c.prepare()
	var response struct{ ID, Token string }
	if e = c.post("register", row{"code": code, "installation": string(id)}, &response); e != nil {
		return c, e
	}
	if response.ID == "" || response.Token == "" {
		return c, errors.New("Invalid registration response")
	}
	c.ID, c.Token = response.ID, response.Token
	return c, save(filepath.Join(root, "config.json"), c)
}

// This preference is local to the signed-in Windows user. No remote job can change it.
const startupKey = `Software\Microsoft\Windows\CurrentVersion\Run`

func startup(enabled *bool) (bool, error) {
	key, _, err := registry.CreateKey(registry.CURRENT_USER, startupKey, registry.QUERY_VALUE|registry.SET_VALUE)
	if err != nil {
		return false, err
	}
	defer key.Close()
	const name = "LabPulse Student"
	if enabled == nil {
		_, _, e := key.GetStringValue(name)
		return e == nil, nil
	}
	if !*enabled {
		return false, key.DeleteValue(name)
	}
	exe, e := os.Executable()
	if e != nil {
		return false, e
	}
	return true, key.SetStringValue(name, "\""+exe+"\"")
}

func launch() error {
	mutex, err := windows.CreateMutex(nil, false, windows.StringToUTF16Ptr(`Local\LabPulseStudentGUI`))
	if err != nil {
		return errors.New("LabPulse is already open or could not start. Check the taskbar.")
	}
	defer windows.CloseHandle(mutex)
	home, e := os.UserHomeDir()
	if e != nil {
		return e
	}
	root := filepath.Join(home, ".labpulse")
	if e = os.MkdirAll(root, 0700); e != nil {
		return e
	}
	if e = os.Chdir(root); e != nil {
		return e
	}
	if f, err := os.OpenFile("marks.csv", os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600); err == nil {
		_, e = f.WriteString(dataset)
		f.Close()
		if e != nil {
			return e
		}
	}
	var saved config
	if data, e := os.ReadFile("config.json"); e == nil {
		json.Unmarshal(data, &saved)
	}
	if saved.Server == "" {
		saved.Server = defaultServer
	}
	saved.prepare()
	profile := lanProfile{saved.Server, saved.Certificate}
	paired := saved.Token != "" && strings.HasPrefix(saved.Server, "https://")
	auto, _ := startup(nil)
	var mw *walk.MainWindow
	var tabs *walk.TabWidget
	var address, code *walk.LineEdit
	var state, stats, filename *walk.Label
	var activity, notice, response *walk.TextLabel
	var source, diagnostic *walk.TextEdit
	var connect, send, clear, importProfile *walk.PushButton
	var startupBox, shareApps, shareEnv, shareEditor *walk.CheckBox
	var apps, env atomic.Bool
	var autoUntil atomic.Int64
	var reviewingSetup bool
	approved := func() bool { return autoUntil.Load() > time.Now().Unix() }
	var autoBox, browserBox *walk.CheckBox
	var browserCode *walk.LineEdit
	var browserStop func()
	var feed *activityFeed
	var chatLog, question *walk.TextEdit
	var ask *walk.PushButton
	var chatStatus *walk.TextLabel
	var latest reply
	setEnabled := func(w interface {
		Enabled() bool
		SetEnabled(bool)
	}, value bool) {
		if w.Enabled() != value {
			w.SetEnabled(value)
		}
	}
	var sending bool
	var lastReply float64
	var folder atomic.Value
	folder.Store(root)
	var destination *walk.Label
	var c config
	var currentCancel context.CancelFunc
	var wake chan struct{}
	var bridgeStop func()
	var reportName string
	fromEditor := false
	navy := walk.RGB(16, 39, 73)
	teal := walk.RGB(6, 113, 99)
	heading := Font{Family: "Segoe UI", PointSize: 13, Bold: true}
	section := func(text string) Label { return Label{Text: text, Font: heading, TextColor: navy} }
	explain := func(text string) TextLabel {
		return TextLabel{MinSize: Size{Width: 320}, Text: text, TextColor: walk.RGB(65, 84, 105)}
	}
	setReport := func(name, body, message string) {
		fromEditor = false
		reportName = name
		filename.SetText(name)
		source.SetText(body)
		diagnostic.SetText(message)
	}
	submit := func(data row) {
		target := c
		if target.Token == "" {
			response.SetText("Connect before sharing.")
			return
		}
		response.SetText("Sending…")
		go func() {
			var ack row
			err := target.post("lab-run", data, &ack)
			mw.Synchronize(func() {
				if err != nil {
					response.SetText(err.Error())
				} else if data["status"] == "Clear" {
					response.SetText("Report removed.")
				} else {
					response.SetText("Shared for 10 minutes. You can remove it now.")
				}
			})
		}()
	}
	openFile := func() {
		dlg := walk.FileDialog{Title: "Choose one source file to preview", Filter: "Source files|*.py;*.js;*.ts;*.java;*.c;*.cpp;*.go;*.cs;*.rs;*.html;*.css;*.sql;*.txt"}
		if ok, _ := dlg.ShowOpen(mw); !ok {
			return
		}
		info, err := os.Stat(dlg.FilePath)
		if err != nil || !info.Mode().IsRegular() || info.Size() > 32000 || len(info.Name()) > 100 {
			response.SetText("Choose a text file up to 32 KB with a short name.")
			return
		}
		raw, err := os.ReadFile(dlg.FilePath)
		if err != nil || !utf8.Valid(raw) || strings.ContainsRune(string(raw), 0) {
			response.SetText("Cannot read this file as UTF-8.")
			return
		}
		setReport(info.Name(), string(raw), "")
		response.SetText("Preview only. Remove any private information before sharing.")
	}
	sendQuestion := func() {
		text := strings.TrimSpace(question.Text())
		if text == "" || len([]rune(text)) > 500 {
			chatStatus.SetText("Enter a question of up to 500 characters.")
			return
		}
		target := c
		if sending || target.Token == "" || latest.Session == 0 {
			return
		}
		data := row{"kind": "help", "practical": latest.Practical, "session": latest.Session, "text": text}
		sending = true
		ask.SetEnabled(false)
		chatStatus.SetText("Sending…")
		go func() {
			var ack row
			err := target.post("student", data, &ack)
			mw.Synchronize(func() {
				if c.Token != target.Token {
					return
				}
				sending = false
				ask.SetEnabled(true)
				if err != nil {
					chatStatus.SetText("Could not send. Wait for a connection and try again.")
					return
				}
				if strings.TrimSpace(question.Text()) == text {
					question.SetText("")
				}
				chatStatus.SetText("Sent to faculty.")
				pulse(wake)
			})
		}()
	}
	toggleBrowser := func() {
		if browserStop != nil {
			browserStop()
			browserStop = nil
		}
		browserCode.SetText("")
		if !browserBox.Checked() || feed == nil {
			return
		}
		key, stop, err := browserBridge(feed)
		if err != nil {
			browserBox.SetChecked(false)
			activity.SetText(err.Error())
			return
		}
		browserStop = stop
		browserCode.SetText(key)
	}
	toggleSetup := func() {
		autoUntil.Store(0)
		if autoBox.Checked() {
			names := make([]string, 0, len(packages))
			for name := range packages {
				names = append(names, name)
			}
			sort.Strings(names)
			reviewingSetup = true
			defer func() { reviewingSetup = false }()
			if c.Token != "" && confirm("Allow faculty at "+c.Server+" to install or update these apps using WinGet defaults for up to two hours while connected?\n\n"+strings.Join(names, ", ")+"\n\nUncheck to stop new automatic requests. Windows can still require approval. Removal always requires confirmation.") {
				autoUntil.Store(time.Now().Add(2 * time.Hour).Unix())
			} else {
				autoBox.SetChecked(false)
			}
		}
		pulse(wake)
	}
	toggleBridge := func() {
		if bridgeStop != nil {
			bridgeStop()
			bridgeStop = nil
			feed.setEditor(nil)
		}
		if shareEditor.Checked() {
			if c.Token == "" {
				shareEditor.SetChecked(false)
				return
			}
			stop, e := editorBridge(root, c, func(message string) { mw.Synchronize(func() { activity.SetText(message) }) }, func(name, body, diagnostic string) {
				mw.Synchronize(func() {
					if !shareEditor.Checked() {
						return
					}
					setReport(name, body, diagnostic)
					fromEditor = true
					response.SetText("Local preview only. Remove private details before sharing.")
					tabs.SetCurrentIndex(1)
				})
			}, feed)
			if e != nil {
				shareEditor.SetChecked(false)
				activity.SetText(e.Error())
				return
			}
			bridgeStop = stop
		}
	}
	begin := func() {
		if currentCancel != nil {
			if bridgeStop != nil {
				bridgeStop()
				bridgeStop = nil
			}
			currentCancel()
			currentCancel = nil
			autoUntil.Store(0)
			autoBox.SetChecked(false)
			autoBox.SetEnabled(false)
			browserBox.SetChecked(false)
			browserBox.SetEnabled(false)
			toggleBrowser()
			latest = reply{}
			lastReply = 0
			sending = false
			chatLog.SetText("")
			question.SetText("")
			ask.SetEnabled(false)
			chatStatus.SetText("Disconnected")
			feed = nil
			c = config{}
			shareEditor.SetChecked(false)
			shareEditor.SetEnabled(false)
			apps.Store(false)
			env.Store(false)
			shareApps.SetChecked(false)
			shareEnv.SetChecked(false)
			setReport("", "", "")
			response.SetText("Disconnected. Reports expire automatically.")
			state.SetText("Disconnected")
			connect.SetText("Connect")
			address.SetEnabled(true)
			importProfile.SetEnabled(true)
			code.SetEnabled(true)
			send.SetEnabled(false)
			clear.SetEnabled(false)
			activity.SetText("No monitoring active")
			stats.SetText("Offline")
			notice.SetText("")
			return
		}
		server := strings.TrimRight(strings.TrimSpace(address.Text()), "/")
		key := strings.TrimSpace(code.Text())
		old := saved
		certificate := ""
		if server == profile.Server {
			certificate = profile.Certificate
		}
		switching := server != old.Server || certificate != old.Certificate
		if switching {
			if err := remember(root, old); err != nil {
				activity.SetText("Could not preserve this pairing. Check the profile folder.")
				return
			}
			if key == "" {
				previous, found := recall(root, server, certificate)
				if !found {
					state.SetText("Enter your pairing code")
					return
				}
				old = previous
			}
		}
		if key == "" && (old.Token == "" || !strings.HasPrefix(server, "https://")) {
			state.SetText("Enter your pairing code")
			return
		}
		connect.SetEnabled(false)
		address.SetEnabled(false)
		importProfile.SetEnabled(false)
		code.SetEnabled(false)
		state.SetText("Connecting…")
		go func() {
			next := old
			var err error
			if key != "" {
				next, err = register(root, server, key, certificate)
			} else if switching {
				err = save(filepath.Join(root, "config.json"), old)
			}
			mw.Synchronize(func() {
				connect.SetEnabled(true)
				if err != nil {
					importProfile.SetEnabled(true)
					state.SetText("Could not connect")
					activity.SetText(err.Error())
					address.SetEnabled(true)
					code.SetEnabled(true)
					return
				}
				c = next
				saved = next
				code.SetText("")
				connect.SetText("Disconnect")
				ctx, cancel := context.WithCancel(context.Background())
				currentCancel = cancel
				wake = make(chan struct{}, 1)
				w := wake
				stream := &activityFeed{wake: w}
				feed = stream
				go notifications(ctx, next, w)
				var m meter
				sample := func() row {
					met := m.sample(root)
					body := row{"metrics": met, "auto_setup": approved()}
					stream.sample(body)
					if apps.Load() {
						body["apps"] = labApps()
					}
					if env.Load() {
						body["environment"] = environment()
					}
					line := fmt.Sprintf("CPU %.0f%%     •     Memory %v%%     •     Free disk %.1f GB", met["cpu"], met["ram"], met["free"])
					mw.Synchronize(func() {
						if ctx.Err() == nil {
							stats.SetText(line)
						}
					})
					return body
				}
				update := func(status, task, note string, info reply) {
					mw.Synchronize(func() {
						if ctx.Err() != nil {
							return
						}
						online := strings.HasPrefix(status, "Connected as")
						if online {
							status = "Connected   /   " + next.ID
						} else if status == "waiting for faculty approval" {
							status = "Awaiting approval   /   " + next.ID
							task = "Ask faculty to approve this computer in Device Registration."
						} else if len(status) > 36 {
							task = status
							status = "Reconnecting   /   " + next.ID
						}
						if online {
							if info.Session != latest.Session || info.Practical != latest.Practical {
								lastReply = 0
								question.SetText("")
							}
							latest = info
							var lines []string
							for _, m := range info.Messages {
								stamp := time.Unix(int64(m.Time), 0).Format("15:04")
								lines = append(lines, stamp+"  "+m.Author+"  ·  "+strings.ReplaceAll(strings.ReplaceAll(m.Text, "\r\n", "\n"), "\n", "\r\n"))
								if m.Author == "Faculty" && tabs.CurrentIndex() == 2 && m.Time > lastReply {
									lastReply = m.Time
								}
							}
							transcript := strings.Join(lines, "\r\n\r\n")
							if chatLog.Text() != transcript {
								chatLog.SetText(transcript)
								chatLog.SetTextSelection(len([]uint16(windows.StringToUTF16(transcript)))-1, -1)
								chatLog.ScrollToCaret()
							}
							if !sending {
								text := "No open request"
								if info.Help != "" {
									text = "Request status · " + info.Help
								}
								if chatStatus.Text() != text {
									chatStatus.SetText(text)
								}
							}
							if tabs.CurrentIndex() != 2 && len(info.Messages) > 0 && info.Messages[len(info.Messages)-1].Author == "Faculty" && info.Messages[len(info.Messages)-1].Time > lastReply {
								note = "Faculty replied · Open Messages. " + info.Notice
							}
						}
						setEnabled(ask, online && !sending)
						setEnabled(autoBox, online || autoBox.Checked())
						setEnabled(browserBox, online || browserBox.Checked())
						if !reviewingSetup && autoBox.Checked() && !approved() {
							autoBox.SetChecked(false)
						}
						if approved() {
							task += "   /   Automatic setup enabled"
						}
						state.SetText(status)
						activity.SetText(task)
						notice.SetText(note)
						setEnabled(send, online)
						setEnabled(clear, online)
						setEnabled(shareEditor, online || shareEditor.Checked())
					})
				}
				go func() {
					err := loop(ctx, root, next, 2*time.Second, sample, scan, func(root string, j job) result {
						if j.Kind == "bundle" || j.Kind == "deliver" {
							root = folder.Load().(string)
						}
						return work(ctx, root, j, approved)
					}, signals{w, update})
					if ctx.Err() == nil && err != nil {
						update("Connection stopped", err.Error(), "", reply{})
						cancel()
					}
				}()
			})
		}()
	}
	cfg := MainWindow{AssignTo: &mw, Title: "LabPulse Student", Font: Font{Family: "Segoe UI", PointSize: 10}, MinSize: Size{Width: 540, Height: 570}, Size: Size{Width: 610, Height: 630}, Layout: VBox{MarginsZero: true, SpacingZero: true}, Children: []Widget{
		Composite{Background: SolidColorBrush{Color: navy}, Layout: VBox{Margins: Margins{Left: 24, Top: 16, Right: 24, Bottom: 18}}, Children: []Widget{
			TextLabel{MinSize: Size{Width: 300}, Text: "LABPULSE     /     STUDENT", TextColor: walk.RGB(98, 224, 202), Font: Font{Family: "Segoe UI", PointSize: 10, Bold: true}},
			Label{AssignTo: &state, Text: "Connect your laptop", TextColor: walk.RGB(255, 255, 255), Font: Font{Family: "Segoe UI", PointSize: 19, Bold: true}},
			Label{AssignTo: &stats, Text: "Your computer stays under your control.", TextColor: walk.RGB(210, 226, 246)},
		}},
		TabWidget{AssignTo: &tabs, Pages: []TabPage{
			{Title: "Connection", Layout: VBox{Margins: Margins{Left: 20, Right: 20, Top: 16, Bottom: 16}, Spacing: 10}, Children: []Widget{
				section("Faculty dashboard"), Composite{Layout: HBox{MarginsZero: true}, Children: []Widget{
					LineEdit{AssignTo: &address, Text: saved.Server}, PushButton{AssignTo: &importProfile, Text: "LAN profile…", OnClicked: func() {
						d := walk.FileDialog{Title: "Choose a trusted LabPulse LAN profile", Filter: "LabPulse LAN|*.json"}
						if ok, _ := d.ShowOpen(mw); !ok {
							return
						}
						p, e := loadProfile(d.FilePath)
						if e != nil {
							activity.SetText(e.Error())
							return
						}
						profile = p
						address.SetText(p.Server)
						activity.SetText("LAN profile ready. Verify the address, then enter your pairing code.")
					}}}},
				Label{Text: "One-use pairing code"}, Composite{Layout: HBox{MarginsZero: true}, Children: []Widget{
					LineEdit{AssignTo: &code, CueBanner: "Enter the code from your instructor", MaxLength: 100}, PushButton{AssignTo: &connect, Text: "Connect", OnClicked: begin}}},
				explain("New registration? Enter a code. To switch back to a paired server, select its profile or address and leave the code blank. Close to disconnect."),
				Composite{Layout: HBox{MarginsZero: true}, Children: []Widget{
					PushButton{Text: "Delivery folder…", OnClicked: func() {
						d := walk.FileDialog{Title: "Choose where to receive class documents"}
						if ok, _ := d.ShowBrowseFolder(mw); ok {
							folder.Store(d.FilePath)
							destination.SetText(d.FilePath)
						}
					}},
					Label{AssignTo: &destination, Text: root, MaxSize: Size{Width: 345}}, HSpacer{}}},
				VSpacer{Size: 6}, section("Current activity"), TextLabel{MinSize: Size{Width: 340}, AssignTo: &activity, Text: "Waiting for connection", TextColor: teal}, TextLabel{MinSize: Size{Width: 340}, AssignTo: &notice, Text: ""},
				VSpacer{}, explain("While connected, faculty receive computer health and tool versions. They can send classroom documents and request fixed checks. Choose automatic installs in Lab setup or approve each request."),
			}},
			{Title: "Share a run", Layout: VBox{Margins: Margins{Left: 20, Right: 20, Top: 16, Bottom: 16}}, Children: []Widget{
				section("Ask faculty for help"), explain("Choose a file from any drive. Review and edit the copy below. The original stays on your laptop."),
				Composite{Layout: HBox{MarginsZero: true}, Children: []Widget{PushButton{Text: "Choose source file…", OnClicked: openFile}, Label{AssignTo: &filename, Text: "No file selected", MaxSize: Size{Width: 310}}, HSpacer{}}},
				TextEdit{AssignTo: &source, MaxLength: 32000, VScroll: true, Font: Font{Family: "Consolas", PointSize: 10}, StretchFactor: 2},
				Label{Text: "Error message or question"}, TextEdit{AssignTo: &diagnostic, VScroll: true, MaxLength: 16000},
				TextLabel{MinSize: Size{Width: 340}, AssignTo: &response, Text: "No report sent.", TextColor: teal},
				Composite{Layout: HBox{MarginsZero: true}, Children: []Widget{
					PushButton{AssignTo: &send, Enabled: false, Text: "Share for 10 minutes", OnClicked: func() {
						if source.Text() == "" && diagnostic.Text() == "" {
							response.SetText("Choose a file or enter a question.")
							return
						}
						if confirm("Share this preview and message with faculty? Check for passwords and private details first.") {
							origin, status := "Student", "Review"
							if fromEditor {
								origin, status = "VS Code", "Failed"
							}
							submit(row{"name": reportName, "source": origin, "status": status, "code": source.Text(), "error": diagnostic.Text()})
						}
					}},
					PushButton{AssignTo: &clear, Enabled: false, Text: "Remove shared report", OnClicked: func() { submit(row{"name": "", "source": "Student", "status": "Clear"}) }},
				}},
			}},
			{Title: "Messages", Layout: VBox{Margins: Margins{Left: 20, Right: 20, Top: 16, Bottom: 16}, Spacing: 9}, Children: []Widget{
				section("Ask faculty"), explain("Describe the problem and what you tried. The last 20 messages are shared with faculty for this practical. Keep passwords out of chat."),
				TextEdit{AssignTo: &chatLog, ReadOnly: true, VScroll: true, StretchFactor: 2},
				TextLabel{AssignTo: &chatStatus, Text: "No open request", MinSize: Size{Width: 340}, TextColor: teal},
				TextEdit{AssignTo: &question, VScroll: true, MaxLength: 500},
				PushButton{AssignTo: &ask, Enabled: false, Text: "Send to faculty", OnClicked: sendQuestion},
			}},
			{Title: "Lab setup", Layout: VBox{Margins: Margins{Left: 20, Right: 20, Top: 16, Bottom: 16}, Spacing: 10}, Children: []Widget{
				section("Faculty software setup"),
				CheckBox{AssignTo: &autoBox, Alignment: AlignHNearVCenter, Enabled: false, Text: "Allow approved installs and updates for this connection", OnClicked: toggleSetup},
				explain("Review the list once. For up to two hours faculty can start WinGet with default settings. Uncheck to stop future automatic requests. Windows security prompts still apply."),
				section("Share a lab browser window"),
				CheckBox{AssignTo: &browserBox, Alignment: AlignHNearVCenter, Enabled: false, Text: "Enable the LabPulse browser extension", OnClicked: toggleBrowser},
				explain("Copy this local key into the extension on this laptop. Choose one classroom window. Faculty see approved site labels and other tabs as anonymous entries. Stop sharing here or in the extension."),
				LineEdit{AssignTo: &browserCode, ReadOnly: true},
				PushButton{Text: "Copy browser key", OnClicked: func() {
					if browserCode.Text() != "" {
						walk.Clipboard().SetText(browserCode.Text())
					}
				}},
				VSpacer{},
			}},
			{Title: "Permissions", Layout: VBox{Margins: Margins{Left: 20, Right: 20, Top: 16, Bottom: 16}, Spacing: 12}, Children: []Widget{
				section("Optional sharing for this session"),
				CheckBox{Alignment: AlignHNearVCenter, AssignTo: &shareApps, Text: "Running coding, editing and chat apps, counts and memory", OnClicked: func() { apps.Store(shareApps.Checked()); pulse(wake) }},
				CheckBox{Alignment: AlignHNearVCenter, AssignTo: &shareEnv, Text: "Development environment checks", OnClicked: func() { env.Store(shareEnv.Checked()); pulse(wake) }},
				explain("Only setup status is shared here. Private paths, environment values, browsing history and keystrokes stay private."),
				CheckBox{Alignment: AlignHNearVCenter, AssignTo: &shareEditor, Enabled: false, Text: "Share VS Code lab tabs, error summaries and run status", OnClicked: toggleBridge},
				explain("Trusted workspace file names and error types update automatically with the extension. Use LabPulse: Run active file for a run result. Review source before sending."),
				VSpacer{Size: 6}, section("Windows sign-in"),
				CheckBox{Alignment: AlignHNearVCenter, AssignTo: &startupBox, Checked: auto, Text: "Open LabPulse at sign-in on this Windows account", OnClicked: func() {
					v := startupBox.Checked()
					if _, e := startup(&v); e != nil {
						startupBox.SetChecked(!v)
						walk.MsgBox(mw, "Startup", e.Error(), walk.MsgBoxIconWarning)
					}
				}},
				explain("Keep the app in a stable location. It opens visibly, reconnects if paired and asks again before any optional sharing."),
				VSpacer{},
			}},
		}},
	}}
	if err := cfg.Create(); err != nil {
		return err
	}
	// Walk can have an outstanding layout waiting to send its result on
	// WM_CLOSE. End this single-window message loop before destroying any
	// controls. The worker and local listeners are closed below on return.
	mw.Closing().Attach(func(cancel *bool, _ walk.CloseReason) {
		*cancel = true
		if currentCancel != nil {
			currentCancel()
		}
		walk.App().Exit(0)
	})
	if paired {
		begin()
	}
	mw.Run()
	if browserStop != nil {
		browserStop()
	}
	if currentCancel != nil {
		currentCancel()
	}
	if bridgeStop != nil {
		bridgeStop()
	}
	return nil
}
