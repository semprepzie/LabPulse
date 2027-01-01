// Package main implements the visible, outbound-only Windows lab client.
package main

import (
	"bytes"
	"crypto/rand"
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"os"
	"path/filepath"
	"regexp"
	"strings"
	"time"
)

type row map[string]any
type inventory map[string]string
type config struct {
	Certificate string `json:"certificate,omitempty"`
	local       *http.Client
	ID          string `json:"id"`
	Token       string `json:"token"`
	Server      string `json:"server"`
	Seq         int64  `json:"seq"`
}
type file struct{ Name, Content, Hash string }
type job struct {
	ID, Kind, Practical string
	Expires             float64
	Payload             struct {
		file
		Package   string
		Automatic bool
		Files     []file
	}
}
type message struct {
	Author, Text string
	Time         float64
}
type reply struct {
	Messages        []message
	Session         float64
	Practical, Help string
	Task            *job
	Notice          string
}
type result struct {
	ID     string `json:"id"`
	OK     bool   `json:"ok"`
	Detail string `json:"detail"`
	Stages []row  `json:"stages,omitempty"`
	MS     int64  `json:"ms,omitempty"`
}

func randomID() string { var data [20]byte; rand.Read(data[:]); return hex.EncodeToString(data[:]) }

var client = &http.Client{Timeout: 15 * time.Second, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}

func (c config) post(route string, data any, out any) error {
	body, err := json.Marshal(data)
	if err != nil {
		return err
	}
	req, err := http.NewRequest("POST", c.Server+"/api/"+route, bytes.NewReader(body))
	if err != nil {
		return err
	}
	req.Header.Set("Content-Type", "application/json")
	if c.Token != "" {
		req.Header.Set("Authorization", "Bearer "+c.Token)
	}
	transport := client
	if c.local != nil {
		transport = c.local
	} else if c.Certificate != "" {
		return errors.New("Reconnect with your LAN profile")
	}
	res, err := transport.Do(req)
	if err != nil {
		return err
	}
	defer res.Body.Close()
	if res.StatusCode != 200 {
		switch res.StatusCode {
		case 403:
			if route == "register" {
				return errors.New("invalid or expired code")
			}
			return errors.New("waiting for faculty approval")
		case 401:
			return errors.New("registration lost or revoked. Disconnect and enter a new code")
		case 409:
			return errors.New("stale request or already paired")
		}
		return fmt.Errorf("%s returned %d", route, res.StatusCode)
	}
	return json.NewDecoder(io.LimitReader(res.Body, 1000000)).Decode(out)
}
func save(path string, v any) error {
	raw, err := json.Marshal(v)
	if err != nil {
		return err
	}
	tmp := path + ".new"
	if err = os.WriteFile(tmp, raw, 0600); err != nil {
		return err
	}
	return os.Rename(tmp, path)
}

var allowedName = regexp.MustCompile("^[a-zA-Z0-9_-][a-zA-Z0-9 _-]{0,59}$")
var reserved = regexp.MustCompile("(?i)^(con|prn|aux|nul|com[0-9]|lpt[0-9])$")

func safeName(name string) bool {
	parts := strings.Split(name, "/")
	if len(parts) > 6 || len(name) > 160 {
		return false
	}
	ext := filepath.Ext(name)
	switch ext {
	case ".pdf", ".txt", ".json", ".csv":
	default:
		return false
	}
	parts[len(parts)-1] = strings.TrimSuffix(parts[len(parts)-1], ext)
	for _, p := range parts {
		if !allowedName.MatchString(p) || reserved.MatchString(p) || strings.TrimSpace(p) != p {
			return false
		}
	}
	return true
}
func deliver(root string, files []file) (string, error) {
	if len(files) < 1 || len(files) > 50 {
		return "", errors.New("invalid file count")
	}
	data := make([][]byte, len(files))
	seen := map[string]bool{}
	total := 0
	for i, f := range files {
		key := strings.ToLower(f.Name)
		raw, err := base64.StdEncoding.DecodeString(f.Content)
		total += len(raw)
		if !safeName(f.Name) || seen[key] || err != nil || total > 512000 || fmt.Sprintf("%x", sha256.Sum256(raw)) != f.Hash {
			return "", errors.New("unsafe path, size or file checksum")
		}
		data[i] = raw
		seen[key] = true
	}
	dir, err := os.MkdirTemp(root, "delivery-")
	if err != nil {
		return "", err
	}
	// OpenRoot also prevents symlink traversal outside this new delivery.
	dest, err := os.OpenRoot(dir)
	if err != nil {
		return "", err
	}
	defer dest.Close()
	for i, f := range files {
		path := filepath.FromSlash(f.Name)
		if err = dest.MkdirAll(filepath.Dir(path), 0700); err != nil {
			return "", err
		}
		handle, e := dest.OpenFile(path, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
		if e != nil {
			return "", e
		}
		_, e = handle.Write(data[i])
		closeErr := handle.Close()
		if e != nil || closeErr != nil {
			return "", errors.New("write failed")
		}
		actual, e := dest.ReadFile(path)
		if e != nil || !bytes.Equal(actual, data[i]) {
			return "", errors.New("verification failed")
		}
	}
	fmt.Println("Received files in", dir)
	return fmt.Sprintf("Verified %d files in %s", len(files), filepath.Base(dir)), nil
}

// Only IDs in this compiled catalog can reach WinGet.
var packages = map[string]string{
	"Cursor":           "Anysphere.Cursor",
	"VSCodium":         "VSCodium.VSCodium",
	"Neovim":           "Neovim.Neovim",
	"Vim":              "Vim.Vim",
	"Obsidian":         "Obsidian.Obsidian",
	"Slack":            "SlackTechnologies.Slack",
	"Teams":            "Microsoft.Teams",
	"Discord":          "Discord.Discord",
	"Windows Terminal": "Microsoft.WindowsTerminal",
	"GitHub CLI":       "GitHub.cli",

	"Python": "Python.Python.3.12", "VS Code": "Microsoft.VisualStudioCode", "Git": "Git.Git",
	"java": "EclipseAdoptium.Temurin.21.JDK", "Node.js": "OpenJS.NodeJS.LTS", "Go": "GoLang.Go",
	"LLVM": "LLVM.LLVM", "PowerShell": "Microsoft.PowerShell", "Sublime Text": "SublimeHQ.SublimeText.4",
	"GitHub Desktop": "GitHub.GitHubDesktop", "Postman": "Postman.Postman",
	"CMake": "Kitware.CMake", "Rust": "Rustlang.Rustup", "Notepad++": "Notepad++.Notepad++",
}

func upgrades(text string) inventory {
	out := inventory{}
	for _, line := range strings.Split(text, "\n") {
		fields := strings.Fields(line)
		for i, v := range fields {
			for name, id := range packages {
				if strings.EqualFold(id, v) && i+2 < len(fields) && len(fields[i+2]) < 48 && fields[i+2] != "winget" {
					out[name] = fields[i+2]
				}
			}
		}
	}
	return out
}
