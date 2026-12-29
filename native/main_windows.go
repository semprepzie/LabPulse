package main

import (
	"bufio"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"golang.org/x/sys/windows"
	"net/url"
	"os"
	"os/exec"
	"path/filepath"

	"strings"
	"time"
)

const defaultServer = "https://labpulse-faculty.onrender.com"

var reader = bufio.NewReader(os.Stdin)

func prompt(s string) string {
	fmt.Print(s)
	v, _ := reader.ReadString('\n')
	return strings.TrimSpace(v)
}
func confirm(s string) bool {
	answer, _ := windows.MessageBox(0, windows.StringToUTF16Ptr(s), windows.StringToUTF16Ptr("LabPulse Student"), windows.MB_YESNO|windows.MB_DEFBUTTON2|windows.MB_ICONQUESTION|windows.MB_SETFOREGROUND)
	return answer == 6 // Win32 IDYES
}
func main() {
	if e := start(); e != nil {
		fmt.Println(e)
		prompt("Press Enter to close.")
	}
}
func start() error {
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
	path := filepath.Join(root, "config.json")
	var c config
	if data, err := os.ReadFile(path); err == nil {
		if json.Unmarshal(data, &c) != nil || c.Server == "" || c.Token == "" {
			return errors.New("Invalid saved registration")
		}
	}
	fmt.Println("LabPulse Student | Windows x64\nShares computer health and development tool versions. Receives checked classroom documents and fixed lab checks.\nNo screen or keystroke capture. Close this window to disconnect. Stop any older client first.")
	if c.Server != "" {
		fmt.Println("Saved server:", c.Server, "  PC:", c.ID)
	}
	choice := strings.ToLower(prompt("Enter Y to connect, PAIR for a new registration or Enter to cancel: "))
	if choice != "y" && choice != "pair" {
		return nil
	}
	if c.Server == "" || choice == "pair" {
		server := strings.TrimRight(prompt("Dashboard URL (Enter for "+defaultServer+"): "), "/")
		if server == "" {
			server = defaultServer
		}
		u, err := url.Parse(server)
		if err != nil || u.Scheme != "https" || u.Hostname() == "" || u.User != nil || u.Path != "" || u.RawQuery != "" || u.Fragment != "" {
			return errors.New("Use the HTTPS address without /join")
		}
		idfile := filepath.Join(root, "installation")
		id, err := os.ReadFile(idfile)
		if os.IsNotExist(err) {
			id = []byte(randomID())
			err = os.WriteFile(idfile, id, 0600)
		}
		if err != nil {
			return err
		}
		fmt.Println("Pairing with", server)
		code := prompt("One-use student code: ")
		c = config{Server: server}
		if e = c.post("register", row{"code": code, "installation": string(id)}, &c); e != nil {
			return e
		}
		if e = save(path, c); e != nil {
			return e
		}
	}
	if !strings.HasPrefix(c.Server, "https://") {
		return errors.New("Use PAIR with an HTTPS server")
	}
	if f, err := os.OpenFile("marks.csv", os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600); err == nil {
		_, err = f.WriteString(dataset)
		f.Close()
		if err != nil {
			return err
		}
	}
	fmt.Println("Connecting", c.ID, "to", c.Server, "\nFiles are saved under", root)
	share := confirm("Optional sharing for this session: report supported running development app names, instance counts and memory usage? Choose No to share only health and tool versions.")
	var m meter
	sample := func() row {
		body := row{"metrics": m.sample(root)}
		if share {
			body["apps"] = labApps()
		}
		return body
	}
	return loop(context.Background(), root, c, 3*time.Second, sample, scan, work)
}
func work(root string, t job) result {
	r := result{ID: t.ID, Detail: "Unsupported request"}
	if time.Now().Unix() >= int64(t.Expires) {
		r.Detail = "Expired"
		return r
	}
	switch t.Kind {
	case "scan":
		r.OK = true
		r.Detail = "Inventory refreshed"
	case "check":
		var free, total, unused uint64
		windows.GetDiskFreeSpaceEx(windows.StringToUTF16Ptr(root+"\\"), &free, &total, &unused)
		return check(root, t, tools(), free)
	case "deliver", "bundle":
		files := t.Payload.Files
		if t.Kind == "deliver" {
			files = []file{t.Payload.file}
		}
		note, err := deliver(root, files)
		if err != nil {
			r.Detail = "File validation or write failed"
		} else {
			r.OK = true
			r.Detail = note
		}
	case "app_install", "app_update":
		id := packages[t.Payload.Package]
		if id == "" || winget() == "" {
			r.Detail = "Unavailable package or WinGet"
			return r
		}
		action := "install"
		if t.Kind == "app_update" {
			action = "upgrade"
		}
		if !confirm("Faculty requests a Windows software change.\n\n" + action + " " + id + " from WinGet?\n\nThe installer can change this PC and request administrator approval. Decline if unexpected.") {
			r.Detail = "Declined on laptop"
			return r
		}
		duration := time.Until(time.Unix(int64(t.Expires), 0))
		if duration < time.Second {
			r.Detail = "Request expired"
			return r
		}
		ctx, cancel := context.WithTimeout(context.Background(), min(duration, 6*time.Minute))
		defer cancel()
		cmd := exec.CommandContext(ctx, winget(), action, "--id", id, "--exact", "--source", "winget", "--interactive")
		cmd.Stdout = os.Stdout
		cmd.Stderr = os.Stderr
		cmd.Stdin = os.Stdin
		if cmd.Run() != nil {
			r.Detail = "WinGet did not complete. Review the local installer."
			return r
		}
		verify := exec.CommandContext(ctx, winget(), "list", "--id", id, "--exact", "--source", "winget", "--disable-interactivity")
		output, err := verify.Output()
		r.OK = err == nil && strings.Contains(strings.ToLower(string(output)), strings.ToLower(id))
		r.Detail = map[bool]string{true: "WinGet confirmed " + id, false: "WinGet could not verify " + id}[r.OK]
	}
	return r
}
