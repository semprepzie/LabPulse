"""Only machine totals and explicitly shared, known development programs."""

import sqlite3
import subprocess
import time

import psutil

from catalog import DATA, TOOLS

from .practical import capabilities
from .toolchains import commands, managed, version

APPLICATIONS = {
    "code": "VS Code",
    "code - insiders": "VS Code",
    "devenv": "Visual Studio",
    "idea64": "IntelliJ IDEA",
    "pycharm64": "PyCharm",
    "eclipse": "Eclipse",
    "androidstudio": "Android Studio",
    "studio64": "Android Studio",
    "notepad++": "Notepad++",
    "sublime_text": "Sublime Text",
    "matlab": "MATLAB",
    "rstudio": "RStudio",
    "mysqlworkbench": "MySQL Workbench",
    "pgadmin4": "pgAdmin",
    "dbeaver": "DBeaver",
    "java": "Java",
    "node": "Node.js",
    "gcc": "GCC",
    "g++": "G++",
    "zig": "Zig",
    "dotnet": ".NET",
    "jupyter-lab": "JupyterLab",
}


def running_apps():
    totals = {}
    for proc in psutil.process_iter(["name", "memory_info"]):
        label = APPLICATIONS.get((proc.info["name"] or "").lower().removesuffix(".exe"))
        if label:
            count, rss = totals.get(label, (0, 0))
            totals[label] = count + 1, rss + getattr(proc.info["memory_info"], "rss", 0)
    return [
        {"name": k, "instances": n, "mb": round(mem / 1e6)}
        for k, (n, mem) in sorted(totals.items())
    ]


def inventory(root):
    caps = capabilities(root)
    caps["Folders"] = "1"
    caps["sqlite3"] = sqlite3.sqlite_version
    try:
        with (root / "marks.csv").open("rb") as f:
            caps["marks.csv"] = (
                "Verified" if f.read(len(DATA) + 1) == DATA else "Mismatch"
            )
    except OSError:
        caps["marks.csv"] = "Missing"
    for name, args in commands(root).items():
        try:
            caps[name] = version(name, args)
        except FileNotFoundError:
            caps[name] = "Missing"
        except (OSError, ValueError, subprocess.SubprocessError):
            caps[name] = "Check failed"
    for tool in TOOLS:
        path = managed(root, tool)
        if path:
            caps[tool] = (path / ".ready").read_text().strip()
    return caps


class Usage:
    def __init__(self):
        self.last = time.monotonic()
        self.io = psutil.net_io_counters()

    def sample(self):
        now = time.monotonic()
        net = psutil.net_io_counters()
        out = {
            "cores": psutil.cpu_count() or 0,
            "memory": round(psutil.virtual_memory().total / 1e9, 1),
        }
        if net and self.io:
            for k, field in (("rx", "bytes_recv"), ("tx", "bytes_sent")):
                out[k] = max(
                    0,
                    round(
                        (getattr(net, field) - getattr(self.io, field))
                        / max(now - self.last, 0.1)
                        / 1000,
                        1,
                    ),
                )
        self.io = net
        self.last = now
        return out
