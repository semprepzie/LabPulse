package main

import (
	"encoding/json"
	"io"
	"net"
	"net/http"
	"os"
	"path/filepath"
	"strings"
	"time"
)

// Only the local VS Code integration can post a status. This listener never
// accepts commands, paths to read, or a destination URL.
func editorBridge(root string, c config, notify func(string), preview func(string, string, string)) (func(), error) {
	listener, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		return nil, err
	}
	path := filepath.Join(root, "editor.json")
	token := randomID()
	if err = save(path, row{"port": listener.Addr().(*net.TCPAddr).Port, "token": token}); err != nil {
		listener.Close()
		return nil, err
	}
	server := &http.Server{ReadTimeout: 3 * time.Second, WriteTimeout: 18 * time.Second, MaxHeaderBytes: 4096}
	server.Handler = http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Method != "POST" || r.URL.Path != "/run" || r.Header.Get("Authorization") != "Bearer "+token || r.Header.Get("Origin") != "" {
			w.WriteHeader(403)
			return
		}
		var run struct{ Name, Status, Code, Error string }
		decoder := json.NewDecoder(http.MaxBytesReader(w, r.Body, 300000))
		decoder.DisallowUnknownFields()
		if decoder.Decode(&run) != nil || decoder.Decode(&struct{}{}) != io.EOF || len(run.Name) == 0 || len(run.Name) > 100 || strings.ContainsAny(run.Name, "/\\:\r\n\x00") {
			w.WriteHeader(400)
			return
		}
		if run.Status == "Preview" && len([]rune(run.Code)) <= 32000 && len([]rune(run.Error)) <= 16000 {
			preview(run.Name, run.Code, run.Error)
			w.WriteHeader(204)
			return
		}
		if run.Code != "" || run.Error != "" || (run.Status != "Running" && run.Status != "Failed" && run.Status != "Passed") {
			w.WriteHeader(400)
			return
		}
		var ack row
		if c.post("lab-run", row{"name": run.Name, "status": run.Status, "source": "VS Code"}, &ack) != nil {
			w.WriteHeader(502)
			return
		}
		notify("VS Code · " + run.Name + " · " + run.Status)
		w.WriteHeader(204)
	})
	go server.Serve(listener)
	return func() { server.Close(); os.Remove(path) }, nil
}

func environment() inventory {
	checks := inventory{}
	for _, key := range []string{"PATH", "JAVA_HOME", "GOPATH", "GOROOT", "VIRTUAL_ENV", "DOTNET_ROOT", "NODE_PATH", "ANDROID_HOME", "RUSTUP_HOME", "CARGO_HOME", "PYTHONPATH"} {
		value := os.Getenv(key)
		checks[key] = "Missing"
		if value == "" {
			continue
		}
		checks[key] = "Set"
		if key == "PATH" || key == "GOPATH" || key == "NODE_PATH" || key == "PYTHONPATH" {
			continue
		}
		// Do not probe network shares or relative paths.
		if filepath.IsAbs(value) && !strings.HasPrefix(value, "\\") {
			checks[key] = "Invalid"
			if stat, err := os.Stat(value); err == nil && stat.IsDir() {
				checks[key] = "Ready"
			}
		}
	}
	return checks
}
