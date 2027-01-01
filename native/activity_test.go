package main

import (
	"encoding/json"
	"encoding/pem"
	"net/http"
	"net/http/httptest"
	"os"
	"os/exec"
	"path/filepath"
	"reflect"
	"strings"
	"testing"
	"time"
)

func TestSetupApproval(t *testing.T) {
	for _, kind := range []string{"app_install", "app_update"} {
		if _, err := installArgs(kind, "Git", true, false); err == nil {
			t.Fatal("expired approval")
		}
		args, err := installArgs(kind, "Git", true, true)
		if err != nil || !strings.Contains(strings.Join(args, " "), "--id Git.Git --exact --source winget --silent --disable-interactivity") {
			t.Fatal(args, err)
		}
	}
	for _, pair := range [][2]string{{"app_remove", "Git"}, {"app_install", "https://example.org"}, {"command", "Git"}} {
		if _, err := installArgs(pair[0], pair[1], true, true); err == nil {
			t.Fatal(pair)
		}
	}
}
func TestFeed(t *testing.T) {
	f := &activityFeed{wake: make(chan struct{}, 1)}
	if f.setEditor([]editorTab{{Name: "C:/private.py"}}) || f.setBrowser([]string{"private title"}) {
		t.Fatal("invalid tab")
	}
	if !f.setBrowser([]string{"Other tab", "MDN"}) || len(f.wake) != 1 {
		t.Fatal("missing notification")
	}
	<-f.wake
	f.setBrowser([]string{"Other tab", "MDN"})
	if len(f.wake) != 0 {
		t.Fatal("unchanged browser triggered a heartbeat")
	}
	f.browserAt = time.Now().Add(-time.Minute)
	body := row{}
	f.sample(body)
	if _, ok := body["browser"]; ok {
		t.Fatal("expired window")
	}
}
func TestDiagnostics(t *testing.T) {
	if _, err := exec.LookPath("node"); err != nil {
		t.Skip("Node required")
	}
	home := t.TempDir()
	root := filepath.Join(home, ".labpulse")
	if err := os.Mkdir(root, 0700); err != nil {
		t.Fatal(err)
	}
	f := &activityFeed{wake: make(chan struct{}, 1)}
	stop, err := editorBridge(root, config{}, func(string) {}, func(string, string, string) {}, f)
	if err != nil {
		t.Fatal(err)
	}
	defer stop()
	cmd := exec.Command("node", "../editor/diagnostics.test.js")
	cmd.Env = append(os.Environ(), "HOME="+home, "USERPROFILE="+home)
	if out, err := cmd.CombinedOutput(); err != nil {
		t.Fatalf("%v %s", err, out)
	}
	body := row{}
	f.sample(body)
	if !reflect.DeepEqual(body["editor"], []editorTab{{Name: "main.py", Active: true, Line: 7, Issue: "Unknown name", Errors: 1}}) {
		t.Fatal(body)
	}
}
func TestLANProfile(t *testing.T) {
	s := httptest.NewTLSServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { w.Write([]byte("{}")) }))
	defer s.Close()
	path := filepath.Join(t.TempDir(), "profile.json")
	cert := string(pem.EncodeToMemory(&pem.Block{Type: "CERTIFICATE", Bytes: s.Certificate().Raw}))
	data, _ := json.Marshal(lanProfile{s.URL, cert})
	if err := os.WriteFile(path, data, 0600); err != nil {
		t.Fatal(err)
	}
	p, err := loadProfile(path)
	if err != nil {
		t.Fatal(err)
	}
	c := config{Server: p.Server, Certificate: p.Certificate}
	c.prepare()
	var out row
	if err := c.post("test", row{}, &out); err != nil {
		t.Fatal(err)
	}
	c.Certificate = "invalid"
	c.prepare()
	if c.post("test", row{}, &out) == nil {
		t.Fatal("invalid certificate accepted")
	}
}

func TestBrowserPanel(t *testing.T) {
	if _, err := exec.LookPath("node"); err != nil {
		t.Skip("Node required")
	}
	stream := &activityFeed{wake: make(chan struct{}, 1)}
	key, stop, err := browserBridge(stream)
	if err != nil {
		t.Fatal(err)
	}
	defer stop()
	path := filepath.Join(t.TempDir(), "browserkey")
	if err := os.WriteFile(path, []byte(key), 0600); err != nil {
		t.Fatal(err)
	}
	if out, err := exec.Command("node", "../browser/panel.test.js", path).CombinedOutput(); err != nil {
		t.Fatalf("%v %s", err, out)
	}
	stream.mu.Lock()
	defer stream.mu.Unlock()
	if stream.browser != nil || stream.browserAt.IsZero() {
		t.Fatal("sharing did not start or stop")
	}
}

func TestPairingsAreIsolated(t *testing.T) {
	root := t.TempDir()
	a := config{Server: "https://demo.invalid", Token: "example", Certificate: "cert"}
	if err := remember(root, a); err != nil {
		t.Fatal(err)
	}
	if _, ok := recall(root, a.Server, "another"); ok {
		t.Fatal("credential crossed certificates")
	}
	if _, ok := recall(root, "https://another.invalid", a.Certificate); ok {
		t.Fatal("credential crossed servers")
	}
	if c, ok := recall(root, a.Server, a.Certificate); !ok || c.Token != a.Token {
		t.Fatal("lost pairing")
	}
}
