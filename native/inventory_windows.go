package main

import (
	"context"
	"fmt"
	"golang.org/x/sys/windows"
	"golang.org/x/sys/windows/registry"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"time"
	"unsafe"
)

func version(path string) string {
	n, _ := windows.GetFileVersionInfoSize(path, nil)
	if n > 0 && n < 1<<20 {
		data := make([]byte, n)
		var info *windows.VS_FIXEDFILEINFO
		if windows.GetFileVersionInfo(path, 0, n, unsafe.Pointer(&data[0])) == nil && windows.VerQueryValue(unsafe.Pointer(&data[0]), "\\", unsafe.Pointer(&info), &n) == nil && info != nil {
			a, b := info.ProductVersionMS, info.ProductVersionLS
			if a != 0 {
				return fmt.Sprintf("%d.%d.%d.%d", a>>16, a&65535, b>>16, b&65535)
			}
		}
	}
	return "Installed"
}

var displayPrefixes = inventory{
	"Cursor":           "cursor",
	"VSCodium":         "vscodium",
	"Neovim":           "neovim",
	"Vim":              "vim ",
	"Obsidian":         "obsidian",
	"Slack":            "slack",
	"Teams":            "microsoft teams",
	"Discord":          "discord",
	"Windows Terminal": "windows terminal",
	"GitHub CLI":       "github cli",

	"VS Code": "microsoft visual studio code", "java": "java ", "Git": "git version ", "Python": "python ", "Node.js": "node.js",
	"CMake": "cmake", "Go": "go programming language", "Notepad++": "notepad++", "Rust": "rustup", "Docker CLI": "docker desktop",
	"IntelliJ IDEA": "intellij idea", "PyCharm": "pycharm", "Android Studio": "android studio", "Sublime Text": "sublime text",
	"PowerShell": "powershell 7", "LLVM": "llvm", "Visual Studio": "visual studio ", "Postman": "postman", "GitHub Desktop": "github desktop",
}

func registered() inventory {
	out := inventory{}
	for _, hive := range []registry.Key{registry.CURRENT_USER, registry.LOCAL_MACHINE} {
		for _, view := range []uint32{registry.WOW64_32KEY, registry.WOW64_64KEY} {
			k, e := registry.OpenKey(hive, `SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall`, registry.READ|view)
			if e != nil {
				continue
			}
			keys, _ := k.ReadSubKeyNames(-1)
			for _, key := range keys {
				entry, e := registry.OpenKey(k, key, registry.QUERY_VALUE)
				if e != nil {
					continue
				}
				title, _, _ := entry.GetStringValue("DisplayName")
				v, _, _ := entry.GetStringValue("DisplayVersion")
				entry.Close()
				title = strings.ToLower(title)
				for label, pattern := range displayPrefixes {
					if strings.HasPrefix(title, pattern) && !strings.Contains(title, "launcher") && !strings.Contains(title, "installer") || label == "java" && (strings.Contains(title, "jdk") || strings.Contains(title, "temurin")) {
						if v == "" || len(v) > 64 {
							v = "Installed"
						}
						out[label] = v + " (registered)"
					}
				}
			}
			k.Close()
		}
	}
	return out
}
func locate(name string, patterns ...string) string {
	candidates := []string{}
	if path, e := exec.LookPath(name); e == nil && filepath.IsAbs(path) && !strings.Contains(strings.ToLower(path), `\windowsapps\python`) {
		candidates = append(candidates, path)
	}
	for _, base := range []string{os.Getenv("ProgramFiles"), os.Getenv("ProgramFiles(x86)"), os.Getenv("LOCALAPPDATA"), os.Getenv("USERPROFILE")} {
		if base == "" {
			continue
		}
		for _, pat := range patterns {
			found, _ := filepath.Glob(filepath.Join(base, pat))
			candidates = append(candidates, found...)
		}
	}
	for _, path := range candidates {
		if info, e := os.Stat(path); e == nil && !info.IsDir() {
			return path
		}
	}
	return ""
}
func javaPath(name string) string {
	if home := os.Getenv("JAVA_HOME"); filepath.IsAbs(home) {
		path := filepath.Join(home, "bin", name)
		if info, e := os.Stat(path); e == nil && !info.IsDir() {
			return path
		}
	}
	var pats []string
	for _, vendor := range []string{"Java", "Eclipse Adoptium", "Microsoft", "Amazon Corretto", "Zulu", "BellSoft", "Semeru", ".jdks", "Programs/Eclipse Adoptium"} {
		pats = append(pats, vendor+"/*/bin/"+name)
	}
	return locate(name, pats...)
}
func tools() inventory {
	return inventory{
		"Cursor":           locate("cursor.exe", "Programs/cursor/Cursor.exe"),
		"VSCodium":         locate("VSCodium.exe", "Programs/VSCodium/VSCodium.exe"),
		"Neovim":           locate("nvim.exe", "Neovim/bin/nvim.exe"),
		"Vim":              locate("vim.exe", "Vim/vim*/vim.exe"),
		"Obsidian":         locate("obsidian.exe", "Programs/obsidian/Obsidian.exe"),
		"Slack":            locate("slack.exe", "slack/slack.exe"),
		"Teams":            locate("ms-teams.exe", "Microsoft/WindowsApps/ms-teams.exe"),
		"Discord":          locate("discord.exe", "Discord/app-*/Discord.exe"),
		"Windows Terminal": locate("wt.exe", "Microsoft/WindowsApps/wt.exe"),
		"GitHub CLI":       locate("gh.exe", "GitHub CLI/gh.exe"),

		"java": javaPath("java.exe"), "javac": javaPath("javac.exe"),
		"Python":  locate("python.exe", "Programs/Python/Python*/python.exe", "Python*/python.exe"),
		"VS Code": locate("Code.exe", "Programs/Microsoft VS Code/Code.exe", "Microsoft VS Code/Code.exe"),
		"Git":     locate("git.exe", "Git/cmd/git.exe", "Programs/Git/cmd/git.exe"), "Node.js": locate("node.exe", "nodejs/node.exe"), "npm": locate("npm.cmd", "nodejs/npm.cmd"),
		"Rust": locate("rustc.exe", ".cargo/bin/rustc.exe"), "Go": locate("go.exe", "Go/bin/go.exe"),
		"CMake": locate("cmake.exe", "CMake/bin/cmake.exe"), "Notepad++": locate("notepad++.exe", "Notepad++/notepad++.exe"),
		"C compiler": locate("gcc.exe", "LLVM/bin/clang.exe"), "C++ compiler": locate("g++.exe", "LLVM/bin/clang++.exe"),
		"SQLite CLI": locate("sqlite3.exe"), "PostgreSQL client": locate("psql.exe", "PostgreSQL/*/bin/psql.exe"),
		"MySQL client": locate("mysql.exe", "MySQL/*/bin/mysql.exe"), ".NET": locate("dotnet.exe", "dotnet/dotnet.exe"),
		"Maven": locate("mvn.cmd"), "Docker CLI": locate("docker.exe", "Docker/Docker/resources/bin/docker.exe"),
		"IntelliJ IDEA":  locate("idea64.exe", "JetBrains/IntelliJ IDEA*/bin/idea64.exe", "Programs/IntelliJ IDEA*/bin/idea64.exe"),
		"PyCharm":        locate("pycharm64.exe", "JetBrains/PyCharm*/bin/pycharm64.exe", "Programs/PyCharm*/bin/pycharm64.exe"),
		"Android Studio": locate("studio64.exe", "Android/Android Studio/bin/studio64.exe"),
		"Sublime Text":   locate("sublime_text.exe", "Sublime Text*/sublime_text.exe"),
		"PowerShell":     locate("pwsh.exe", "PowerShell/*/pwsh.exe"),
		"LLVM":           locate("clang.exe", "LLVM/bin/clang.exe"),
		"Visual Studio":  locate("devenv.exe", "Microsoft Visual Studio/*/*/Common7/IDE/devenv.exe"),
		"Postman":        locate("Postman.exe", "Postman/Postman.exe"),
		"GitHub Desktop": locate("GitHubDesktop.exe", "GitHubDesktop/GitHubDesktop.exe"),
		"Gradle":         locate("gradle.bat"), "pnpm": locate("pnpm.cmd"), "Yarn": locate("yarn.cmd"), "uv": locate("uv.exe"),
		"PHP": locate("php.exe"), "Ruby": locate("ruby.exe"), "R": locate("Rscript.exe", "R/*/bin/Rscript.exe"),
	}
}
func winget() string {
	path := filepath.Join(os.Getenv("LOCALAPPDATA"), "Microsoft", "WindowsApps", "winget.exe")
	if filepath.IsAbs(path) {
		if _, err := os.Stat(path); err == nil {
			return path
		}
	}
	return ""
}
func scan() inventory {
	caps := registered()
	for name, id := range packages {
		if _, err := os.Stat("installed-" + id + ".json"); err == nil {
			caps["managed."+name] = id
		}
	}
	caps["marks.csv"] = "Missing"
	if raw, err := os.ReadFile("marks.csv"); err == nil {
		caps["marks.csv"] = "Mismatch"
		if string(raw) == dataset {
			caps["marks.csv"] = "Verified"
		}
	}
	for name, path := range tools() {
		if path != "" {
			if v := version(path); v != "Installed" || caps[name] == "" {
				caps[name] = v
			}
		} else if caps[name] == "" {
			caps[name] = "Missing"
		}
	}
	caps["Client"] = "Windows"
	caps["Folders"] = "1"
	caps["arch"] = "x64"
	caps["OS"] = fmt.Sprintf("Windows build %d", windows.RtlGetVersion().BuildNumber)
	caps["WinGet"] = "Missing"
	if path := winget(); path != "" {
		caps["WinGet"] = "Installed"
		caps["Updates"] = "Unavailable"
		ctx, cancel := context.WithTimeout(context.Background(), 30*time.Second)
		defer cancel()
		probe := exec.CommandContext(ctx, path, "list", "--upgrade-available", "--source", "winget", "--disable-interactivity")
		probe.SysProcAttr = probeAttrs
		output, e := probe.Output()
		if e == nil {
			caps["Updates"] = "Checked via WinGet"
			for label, v := range upgrades(string(output)) {
				caps["update."+label] = v
			}
		}
	}
	return caps
}
