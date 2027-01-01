package main

import (
	"golang.org/x/sys/windows"
	"net"
	"runtime"
	"strings"
	"time"
	"unsafe"
)

var kernel = windows.NewLazySystemDLL("kernel32.dll")

type meter struct {
	idle, total, rx, tx uint64
	last                time.Time
}

func (m *meter) sample(root string) row {
	mem := struct {
		Length, Load     uint32
		Total, Available uint64
		More             [5]uint64
	}{}
	mem.Length = uint32(unsafe.Sizeof(mem))
	kernel.NewProc("GlobalMemoryStatusEx").Call(uintptr(unsafe.Pointer(&mem)))
	up, _, _ := kernel.NewProc("GetTickCount64").Call()
	var idle, k, u, free, total, unused uint64
	kernel.NewProc("GetSystemTimes").Call(uintptr(unsafe.Pointer(&idle)), uintptr(unsafe.Pointer(&k)), uintptr(unsafe.Pointer(&u)))
	windows.GetDiskFreeSpaceEx(windows.StringToUTF16Ptr(root+"\\"), &free, &total, &unused)
	cpu, disk := 0., 0.
	if k+u > m.total && idle >= m.idle && idle-m.idle <= k+u-m.total {
		cpu = 100 * (1 - float64(idle-m.idle)/float64(k+u-m.total))
	}
	if total > 0 && free <= total {
		disk = 100 * (1 - float64(free)/float64(total))
	}
	var rx, tx uint64
	interfaces, _ := net.Interfaces()
	for _, iface := range interfaces {
		if iface.Flags&net.FlagLoopback != 0 || iface.Flags&net.FlagUp == 0 {
			continue
		}
		r := windows.MibIfRow2{InterfaceIndex: uint32(iface.Index)}
		if windows.GetIfEntry2Ex(0, &r) == nil {
			rx += r.InOctets
			tx += r.OutOctets
		}
	}
	rate := func(v, prev uint64) int64 {
		if m.last.IsZero() || v < prev {
			return 0
		}
		return int64(float64(v-prev) / time.Since(m.last).Seconds() / 1000)
	}
	data := row{"cores": runtime.NumCPU(), "memory": float64(mem.Total/100000000) / 10, "ram": mem.Load, "available": float64(mem.Available/10000000) / 100, "cpu": cpu, "disk": disk, "free": float64(free/10000000) / 100, "uptime": up / 1000, "rx": rate(rx, m.rx), "tx": rate(tx, m.tx)}
	*m = meter{idle, k + u, rx, tx, time.Now()}
	return data
}

// Only aggregate approved development applications when locally opted in.
func labApps() []row {
	apps := map[string]string{
		"cursor.exe":          "Cursor",
		"vscodium.exe":        "VSCodium",
		"nvim.exe":            "Neovim",
		"vim.exe":             "Vim",
		"obsidian.exe":        "Obsidian",
		"slack.exe":           "Slack",
		"ms-teams.exe":        "Teams",
		"discord.exe":         "Discord",
		"wt.exe":              "Windows Terminal",
		"gh.exe":              "GitHub CLI",
		"windowsterminal.exe": "Windows Terminal", "teams.exe": "Teams", "gvim.exe": "Vim",
		"code.exe": "VS Code", "sublime_text.exe": "Sublime Text", "postman.exe": "Postman", "githubdesktop.exe": "GitHub Desktop", "idea64.exe": "IntelliJ IDEA", "pycharm64.exe": "PyCharm", "devenv.exe": "Visual Studio", "java.exe": "Java", "python.exe": "Python", "node.exe": "Node.js", "notepad++.exe": "Notepad++", "eclipse.exe": "Eclipse", "studio64.exe": "Android Studio", "gcc.exe": "GCC", "dotnet.exe": ".NET"}
	type usage struct {
		count int
		bytes uintptr
	}
	totals := map[string]usage{}
	h, e := windows.CreateToolhelp32Snapshot(windows.TH32CS_SNAPPROCESS, 0)
	if e != nil {
		return nil
	}
	defer windows.CloseHandle(h)
	var proc windows.ProcessEntry32
	proc.Size = uint32(unsafe.Sizeof(proc))
	counters := kernel.NewProc("K32GetProcessMemoryInfo")
	for e = windows.Process32First(h, &proc); e == nil; e = windows.Process32Next(h, &proc) {
		label := apps[strings.ToLower(windows.UTF16ToString(proc.ExeFile[:]))]
		if label == "" {
			continue
		}
		n := totals[label]
		n.count++
		if handle, err := windows.OpenProcess(windows.PROCESS_QUERY_LIMITED_INFORMATION, false, proc.ProcessID); err == nil {
			var info struct {
				Size, Faults  uint32
				Peak, Working uintptr
				Rest          [6]uintptr
			}
			info.Size = uint32(unsafe.Sizeof(info))
			if ok, _, _ := counters.Call(uintptr(handle), uintptr(unsafe.Pointer(&info)), uintptr(info.Size)); ok != 0 {
				n.bytes += info.Working
			}
			windows.CloseHandle(handle)
		}
		totals[label] = n
	}
	out := []row{}
	for name, n := range totals {
		out = append(out, row{"name": name, "instances": n.count, "mb": n.bytes / 1000000})
	}
	return out
}
