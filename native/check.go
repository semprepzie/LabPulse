package main

import (
	"context"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"syscall"
	"time"
)

var probeAttrs *syscall.SysProcAttr

var needs = map[string][]string{
	"python": {"Python", "marks.csv"}, "pandas": {"Python", "numpy", "pandas", "marks.csv"},
	"sqlite": {"Python", "sqlite3"}, "java": {"java", "javac"}, "javascript": {"Node.js", "npm"},
	"c": {"C compiler"}, "cpp": {"C++ compiler"},
}

// Compile or run only built-in exercises. No source, executable path or flags from the network.
const dataset = "marks\n12\n18\n20\n"

func check(root string, t job, paths inventory, free uint64) result {
	start := time.Now()
	r := result{ID: t.ID, OK: true, Detail: "Verified 50"}
	stage := func(name string, ok bool, note string) {
		state := "PASS"
		if !ok {
			state = "FAIL"
			if r.OK {
				r.Detail = name + " failed"
			}
			r.OK = false
		}
		r.Stages = append(r.Stages, row{"name": name, "state": state, "evidence": note})
	}
	dir, err := os.MkdirTemp(root, "check-")
	if err == nil {
		defer os.RemoveAll(dir)
	}
	run := func(name string, args ...string) (string, bool) {
		if err != nil || !filepath.IsAbs(name) {
			return "", false
		}
		ctx, cancel := context.WithTimeout(context.Background(), 35*time.Second)
		defer cancel()
		cmd := exec.CommandContext(ctx, name, args...)
		cmd.SysProcAttr = probeAttrs
		cmd.Dir = dir
		out, e := cmd.Output()
		return strings.TrimSpace(string(out)), e == nil
	}
	py := paths["Python"]
	for _, name := range needs[t.Practical] {
		ok := paths[name] != ""
		switch name {
		case "marks.csv":
			raw, readErr := os.ReadFile(filepath.Join(root, name))
			ok = err == nil && readErr == nil && string(raw) == dataset && os.WriteFile(filepath.Join(dir, name), raw, 0600) == nil
		case "numpy", "pandas", "sqlite3":
			_, ok = run(py, "-I", "-c", "import "+name)
		}
		stage(name, ok, map[bool]string{true: "Available", false: "Not available to this process"}[ok])
	}
	stage("Disk space", err == nil && free > 10000000, "Requires 10 MB free and a writable workspace")
	var out string
	ok := false
	if r.OK {
		switch t.Practical {
		case "python":
			out, ok = run(py, "-I", "-c", "import csv;print(sum(int(r['marks']) for r in csv.DictReader(open('marks.csv'))))")
		case "pandas":
			out, ok = run(py, "-I", "-c", "import pandas as p; print(p.read_csv('marks.csv').marks.sum())")
		case "sqlite":
			out, ok = run(py, "-I", "-c", "import sqlite3;print(sqlite3.connect(':memory:').execute('select 12+18+20').fetchone()[0])")
		case "javascript":
			out, ok = run(paths["Node.js"], "-e", "console.log(12+18+20)")
		case "java":
			if os.WriteFile(filepath.Join(dir, "Main.java"), []byte("class Main {public static void main(String[] a){System.out.print(12+18+20);}}"), 0600) == nil {
				if _, compiled := run(paths["javac"], "Main.java"); compiled {
					out, ok = run(paths["java"], "-cp", dir, "Main")
				}
			}
		case "c", "cpp":
			src := "main." + t.Practical
			if os.WriteFile(filepath.Join(dir, src), []byte("#include <stdio.h>\nint main(){printf(\"%d\",12+18+20);return 0;}"), 0600) == nil {
				if _, compiled := run(paths[needs[t.Practical][0]], src, "-o", "main.exe"); compiled {
					out, ok = run(filepath.Join(dir, "main.exe"))
				}
			}
		}
	}
	for _, step := range []string{"Execution", "Output file", "Verification"} {
		if !r.OK {
			r.Stages = append(r.Stages, row{"name": step, "state": "SKIPPED", "evidence": "Prerequisite failed"})
			continue
		}
		path := filepath.Join(dir, "output.txt")
		switch step {
		case "Execution":
			stage(step, ok, "Fixed reference program")
		case "Output file":
			stage(step, os.WriteFile(path, []byte(out), 0600) == nil, "Local output")
		case "Verification":
			data, e := os.ReadFile(path)
			stage(step, e == nil && string(data) == "50", "Expected 50")
		}
	}
	r.MS = time.Since(start).Milliseconds()
	return r
}
