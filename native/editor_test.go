package main

import (
	"encoding/json"
	"fmt"
	"net/http"
	"net/http/httptest"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
)

func TestEditor(t *testing.T) {
	if _, err := exec.LookPath("node"); err != nil {
		t.Skip("Node required for editor test")
	}
	if _, err := exec.LookPath("python"); err != nil {
		t.Skip("Python required for editor test")
	}
	home := t.TempDir()
	root := filepath.Join(home, ".labpulse")
	if err := os.Mkdir(root, 0700); err != nil {
		t.Fatal(err)
	}
	seen := make(chan string, 10)
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		var data inventory
		if r.URL.Path != "/api/lab-run" || r.Header.Get("Authorization") != "Bearer device" || json.NewDecoder(r.Body).Decode(&data) != nil || (len(data) != 3 && !(len(data) == 4 && data["category"] == "NameError" && data["status"] == "Failed")) || data["source"] != "VS Code" {
			t.Error("unexpected report")
		}
		if data["status"] == "Failed" && data["category"] != "NameError" {
			t.Error("missing runtime category")
		}
		seen <- data["name"] + " " + data["status"]
		fmt.Fprint(w, "{}")
	}))
	defer server.Close()
	stop, err := editorBridge(root, config{Server: server.URL, Token: "device"}, func(string) {}, func(name, body, err string) {
		if name != "test.py" || body != "print(missing)" || !strings.Contains(err, "NameError") {
			t.Error("invalid local preview")
		}
		seen <- "private preview"
	})
	if err != nil {
		t.Fatal(err)
	}
	defer stop()
	var info struct {
		Port  int
		Token string
	}
	raw, err := os.ReadFile(filepath.Join(root, "editor.json"))
	if err != nil || json.Unmarshal(raw, &info) != nil {
		t.Fatal("missing bridge")
	}
	url := fmt.Sprintf("http://127.0.0.1:%d/run", info.Port)
	for _, test := range []struct {
		token, origin, body string
		want                int
	}{
		{"invalid", "", "{}", 403},
		{info.Token, "https://example.org", "{}", 403},
		{info.Token, "", `{"name":"t.js","status":"Running","code":"secret"}`, 400},
		{info.Token, "", `{"name":"../t.js","status":"Running"}`, 400},
	} {
		req, _ := http.NewRequest("POST", url, strings.NewReader(test.body))
		req.Header.Set("Authorization", "Bearer "+test.token)
		req.Header.Set("Origin", test.origin)
		res, err := client.Do(req)
		if err != nil {
			t.Fatal(err)
		}
		res.Body.Close()
		if res.StatusCode != test.want {
			t.Fatal(res.StatusCode)
		}
	}
	cmd := exec.Command("node", "../editor/extension.test.js")
	cmd.Env = append(os.Environ(), "HOME="+home, "USERPROFILE="+home)
	if out, err := cmd.CombinedOutput(); err != nil {
		t.Fatalf("%v %s", err, out)
	}
	for _, want := range []string{"test.js Running", "test.js Passed", "test.py Running", "test.py Failed", "private preview"} {
		select {
		case got := <-seen:
			if got != want {
				t.Fatalf("got %s want %s", got, want)
			}
		default:
			t.Fatal("missing " + want)
		}
	}
	if len(seen) != 0 {
		t.Error("unexpected uploads")
	}
}

func TestEnvironmentOnlyReportsStatus(t *testing.T) {
	t.Setenv("NODE_PATH", "private value")
	t.Setenv("OTHER_KEY", "secret")
	t.Setenv("JAVA_HOME", t.TempDir())
	checks := environment()
	if checks["NODE_PATH"] != "Set" || checks["OTHER_KEY"] != "" || checks["JAVA_HOME"] != "Ready" {
		t.Fatal(checks)
	}
}
