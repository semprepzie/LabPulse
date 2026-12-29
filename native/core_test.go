package main

import (
	"context"
	"crypto/sha256"
	"encoding/base64"
	"encoding/json"
	"fmt"
	"net/http"
	"net/http/httptest"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"strings"
	"sync/atomic"
	"testing"
	"time"
)

func TestFiles(t *testing.T) {
	root := t.TempDir()
	f := file{"Lab 1/marks.csv", base64.StdEncoding.EncodeToString([]byte("50")), fmt.Sprintf("%x", sha256.Sum256([]byte("50")))}
	if _, e := deliver(root, []file{f}); e != nil {
		t.Fatal(e)
	}
	matches, _ := filepath.Glob(filepath.Join(root, "*", "Lab 1", "marks.csv"))
	if len(matches) != 1 {
		t.Fatal(matches)
	}
	if _, e := deliver(root, []file{f, f}); e == nil {
		t.Fatal("duplicate")
	}
	for _, name := range []string{"../marks.csv", "a/CON.txt", "run.exe", "folder\\x.csv", "x.ps1.txt", "/x.txt", "a:b.txt", "x/aux.pdf"} {
		if safeName(name) {
			t.Fatal(name)
		}
	}
	f.Hash = "changed"
	if _, e := deliver(root, []file{f}); e == nil {
		t.Fatal("checksum")
	}
}
func TestProtocol(t *testing.T) {
	s := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path != "/api/heartbeat" || r.Header.Get("Authorization") != "Bearer device" {
			t.Error("wrong route")
		}
		fmt.Fprint(w, `{"task":{"kind":"deliver","payload":{"name":"lab.txt","content":"eA==","hash":"abc"}}}`)
	}))
	defer s.Close()
	var out reply
	c := config{Server: s.URL, Token: "device"}
	if e := c.post("heartbeat", row{"seq": 1}, &out); e != nil || out.Task.Payload.Name != "lab.txt" {
		t.Fatal(e)
	}
	b, _ := json.Marshal(c)
	if !strings.Contains(string(b), `"server":`) {
		t.Fatal("config compatibility")
	}
}
func TestUpdates(t *testing.T) {
	u := upgrades("Git Git.Git 2.1 2.2 winget\nExtra Strange.Git.Git 3 4 winget\nVS Microsoft.VisualStudioCode 1.0 1.3")
	if len(u) != 2 || u["Git"] != "2.2" || u["VS Code"] != "1.3" {
		t.Fatal(u)
	}
}
func TestExercises(t *testing.T) {
	if runtime.GOOS != "linux" {
		t.Skip("Linux integration host")
	}
	p := inventory{}
	for label, name := range map[string]string{"Python": "python3", "java": "java", "javac": "javac", "C compiler": "gcc", "C++ compiler": "g++", "Node.js": "node", "npm": "npm"} {
		p[label], _ = exec.LookPath(name)
	}
	for _, k := range []string{"python", "java", "sqlite", "javascript", "c", "cpp"} {
		if p[needs[k][0]] == "" || k == "java" && p["javac"] == "" {
			continue
		}
		root := t.TempDir()
		os.WriteFile(filepath.Join(root, "marks.csv"), []byte(dataset), 0600)
		r := check(root, job{Practical: k}, p, 50000000)
		t.Log(k, r.OK)
		if !r.OK || len(r.Stages) != len(needs[k])+4 {
			t.Error(r)
		}
	}
}

func TestWorkerKeepsHeartbeat(t *testing.T) {
	ctx, cancel := context.WithTimeout(context.Background(), 3*time.Second)
	defer cancel()
	release := make(chan struct{}, 1)
	var busy, acks, runs atomic.Int32
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "/api/result" {
			acks.Add(1)
			if acks.Load() > 1 {
				cancel()
			}
			fmt.Fprint(w, `{"ok":true}`)
			return
		}
		var body row
		json.NewDecoder(r.Body).Decode(&body)
		if body["busy"] == "app_install" && busy.Add(1) == 3 {
			release <- struct{}{}
		}
		fmt.Fprint(w, `{"task":{"kind":"app_install","id":"123456789abcdef123456789","payload":{"package":"Git"}}}`)
	}))
	defer srv.Close()
	worker := func(root string, t job) result {
		runs.Add(1)
		select {
		case <-release:
		case <-ctx.Done():
		}
		return result{ID: t.ID, Detail: "declined"}
	}
	loop(ctx, t.TempDir(), config{Server: srv.URL}, 5*time.Millisecond, func() row { return row{} }, func() inventory { return inventory{} }, worker)
	if runs.Load() != 1 || busy.Load() < 3 || acks.Load() != 2 {
		t.Fatalf("runs=%d busy=%d acks=%d", runs.Load(), busy.Load(), acks.Load())
	}
}
