package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net"
	"net/http"
	"reflect"
	"regexp"
	"strings"
	"sync"
	"time"
	"unicode"
)

type editorTab struct {
	Name   string `json:"name"`
	Active bool   `json:"active"`
	Errors int    `json:"errors"`
	Line   int    `json:"line"`
	Issue  string `json:"issue"`
}

var issueLabels = map[string]bool{"": true, "Syntax error": true, "Missing dependency": true, "Unknown name": true, "Type mismatch": true, "Editor error": true, "Undefined reference": true}
var sourceFile = regexp.MustCompile(`(?i)\.(py|js|ts|tsx|jsx|java|c|h|cpp|cc|cs|go|rs|php|rb|html|css|sql|kt|swift|dart|r|lua|vue|scala)$`)
var labSites = map[string]bool{"MDN": true, "Python Docs": true, "Microsoft Learn": true, "Node.js": true, "Java Docs": true, "Go Docs": true, "Rust Docs": true, "W3Schools": true, "VS Code Docs": true, "Stack Overflow": true, "Other tab": true}

// A short lease clears the last view even if the editor or browser crashes.
type activityFeed struct {
	mu                  sync.Mutex
	wake                chan struct{}
	editor              []editorTab
	browser             []string
	editorAt, browserAt time.Time
}

func (f *activityFeed) setEditor(tabs []editorTab) bool {
	if len(tabs) > 64 {
		return false
	}
	for _, t := range tabs {
		if !sourceFile.MatchString(t.Name) || len([]rune(t.Name)) > 100 || strings.ContainsAny(t.Name, "/\\:") || strings.IndexFunc(t.Name, unicode.IsControl) >= 0 || !issueLabels[t.Issue] || t.Line < 0 || t.Line > 10000000 || t.Errors < 0 || t.Errors > 10000 {
			return false
		}
	}
	f.mu.Lock()
	defer f.mu.Unlock()
	if !reflect.DeepEqual(f.editor, tabs) {
		pulse(f.wake)
	}
	f.editor = tabs
	f.editorAt = time.Now()
	return true
}
func (f *activityFeed) setBrowser(tabs []string) bool {
	if len(tabs) > 100 {
		return false
	}
	for _, t := range tabs {
		if !labSites[t] {
			return false
		}
	}
	f.mu.Lock()
	defer f.mu.Unlock()
	if !reflect.DeepEqual(f.browser, tabs) {
		pulse(f.wake)
	}
	f.browser = tabs
	f.browserAt = time.Now()
	return true
}
func (f *activityFeed) sample(body row) {
	f.mu.Lock()
	defer f.mu.Unlock()
	if time.Since(f.editorAt) < 12*time.Second {
		body["editor"] = f.editor
	}
	if time.Since(f.browserAt) < 12*time.Second {
		body["browser"] = f.browser
	}
}

func decodeBody(w http.ResponseWriter, r *http.Request, v any, limit int64) bool {
	d := json.NewDecoder(http.MaxBytesReader(w, r.Body, limit))
	d.DisallowUnknownFields()
	return d.Decode(v) == nil && d.Decode(&struct{}{}) == io.EOF
}

// An independently authorized browser session can only post site categories.
func browserBridge(f *activityFeed) (string, func(), error) {
	listener, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		return "", nil, err
	}
	token := randomID()
	server := &http.Server{ReadTimeout: 3 * time.Second, WriteTimeout: 3 * time.Second, MaxHeaderBytes: 4096}
	var once sync.Once
	stop := func() { once.Do(func() { server.Close(); f.setBrowser(nil) }) }
	server.Handler = http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		origin := r.Header.Get("Origin")
		if r.Method != "POST" || r.URL.Path != "/browser" || r.Header.Get("Authorization") != "Bearer "+token || !strings.HasPrefix(origin, "chrome-extension://") {
			w.WriteHeader(403)
			return
		}
		var tabs []string
		if !decodeBody(w, r, &tabs, 4096) || !f.setBrowser(tabs) {
			w.WriteHeader(400)
			return
		}
		w.WriteHeader(204)
	})
	go server.Serve(listener)
	return fmt.Sprintf("%d-%s", listener.Addr().(*net.TCPAddr).Port, token), stop, nil
}

func installArgs(kind, name string, automatic, approved bool) ([]string, error) {
	id := packages[name]
	action := map[string]string{"app_install": "install", "app_update": "upgrade", "app_remove": "uninstall"}[kind]
	if id == "" || action == "" {
		return nil, errors.New("Unknown package or operation")
	}
	args := []string{action, "--id", id, "--exact", "--source", "winget"}
	if !automatic {
		return append(args, "--interactive"), nil
	}
	if !approved || action == "uninstall" {
		return nil, errors.New("Automatic setup unavailable or approval expired")
	}
	// No arbitrary flags, elevation, agreement acceptance, or dialog automation.
	return append(args, "--silent", "--disable-interactivity"), nil
}
