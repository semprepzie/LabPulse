package main

import (
	"context"
	"encoding/json"
	"errors"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"syscall"
	"time"

	"golang.org/x/sys/windows"
)

const defaultServer = "https://labpulse.varmalabs.tech"

// Read-only probes present results in the GUI. Keep interactive installers visible.
func init() { probeAttrs = &syscall.SysProcAttr{CreationFlags: windows.CREATE_NO_WINDOW} }

func confirm(s string) bool {
	answer, _ := windows.MessageBox(0, windows.StringToUTF16Ptr(s), windows.StringToUTF16Ptr("LabPulse Student"), windows.MB_YESNO|windows.MB_DEFBUTTON2|windows.MB_ICONQUESTION|windows.MB_SETFOREGROUND)
	return answer == 6 // Win32 IDYES
}
func work(parent context.Context, root string, t job, approved func() bool) result {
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
	case "app_install", "app_update", "app_remove":
		id := packages[t.Payload.Package]
		if id == "" || winget() == "" {
			r.Detail = "Unavailable package or WinGet"
			return r
		}
		action := "install"
		if t.Kind == "app_update" {
			action = "upgrade"
		}
		receipt := filepath.Join(root, "installed-"+id+".json")
		if t.Kind == "app_remove" {
			var record inventory
			data, err := os.ReadFile(receipt)
			if err != nil || json.Unmarshal(data, &record) != nil || record["id"] != id {
				r.Detail = "Removal restricted to LabPulse installs"
				return r
			}
			action = "uninstall"
		}
		if !t.Payload.Automatic && !confirm("Faculty requests a Windows software change.\n\n"+action+" "+id+" from WinGet?\n\nThe installer can change this PC and request administrator approval. Decline if unexpected.") {
			r.Detail = "Declined on laptop"
			return r
		}
		duration := time.Until(time.Unix(int64(t.Expires), 0))
		if duration < time.Second {
			r.Detail = "Request expired"
			return r
		}
		ctx, cancel := context.WithTimeout(parent, min(duration, 6*time.Minute))
		defer cancel()
		if action == "install" {
			// Never claim an existing user installation as managed.
			lookup := exec.CommandContext(ctx, winget(), "list", "--id", id, "--exact", "--source", "winget", "--disable-interactivity")
			lookup.SysProcAttr = probeAttrs
			var exit *exec.ExitError
			if err := lookup.Run(); !errors.As(err, &exit) || uint32(exit.ExitCode()) != 0x8a150014 {
				r.Detail = "Already installed or WinGet unable to verify absence. Check local WinGet setup and rescan."
				return r
			}
		}
		args, policyErr := installArgs(t.Kind, t.Payload.Package, t.Payload.Automatic, approved())
		if policyErr != nil {
			r.Detail = policyErr.Error()
			return r
		}
		cmd := exec.CommandContext(ctx, winget(), args...)
		if t.Payload.Automatic {
			cmd.SysProcAttr = probeAttrs
		} else {
			cmd.SysProcAttr = &syscall.SysProcAttr{CreationFlags: windows.CREATE_NEW_CONSOLE}
		}
		if cmd.Run() != nil {
			r.Detail = "WinGet did not complete. Review the local installer."
			if t.Payload.Automatic {
				r.Detail = "Automatic setup failed. Check WinGet agreements and administrator permissions, then retry interactively."
			}
			return r
		}
		verify := exec.CommandContext(ctx, winget(), "list", "--id", id, "--exact", "--source", "winget", "--disable-interactivity")
		verify.SysProcAttr = probeAttrs
		output, err := verify.Output()
		r.OK = err == nil && strings.Contains(strings.ToLower(string(output)), strings.ToLower(id))
		if action == "uninstall" {
			var exit *exec.ExitError
			r.OK = errors.As(err, &exit) && uint32(exit.ExitCode()) == 0x8a150014
			if r.OK {
				os.Remove(receipt)
			}
		} else if r.OK && action == "install" {
			save(receipt, inventory{"id": id})
		}
		r.Detail = map[bool]string{true: "WinGet confirmed " + action + " " + id, false: "WinGet could not verify " + id}[r.OK]
	}
	return r
}
