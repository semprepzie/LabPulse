"""Shared immutable exercise and installation policy."""

import hashlib

PACKAGES = {
    "pandas": "2.2.3",
    "numpy": "2.2.6",
    "requests": "2.32.5",
    "matplotlib": "3.10.3",
    "openpyxl": "3.1.5",
}
TITLES = {
    "python": "Basic Python",
    "pandas": "Python Data Analysis",
    "sqlite": "SQLite Database",
    "c": "C Programming",
    "java": "Java Programming",
}
NEEDS = {
    "python": ["Python", "marks.csv"],
    "pandas": ["Python", "numpy", "pandas", "marks.csv"],
    "sqlite": ["Python", "sqlite3"],
    "c": ["C compiler"],
    "java": ["java", "javac"],
}
DATA = b"marks\n12\n18\n20\n"
STARTER = "marks = [12, 18, 20]\nprint(sum(marks))"


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


# The faculty selects a key. Only the installed agent decides how to provision it.
TOOLS = {"node": "22.20.0", "zig": "0.13.0", "jdk": "21.0.13.1"}
TOOL_LABELS = {
    "node": "Node.js + npm",
    "zig": "Zig C / C++",
    "jdk": "Java runtime + Eclipse compiler",
}
TITLES.update({"javascript": "JavaScript · Node.js", "cpp": "C++ Programming"})
NEEDS.update({"javascript": ["Node.js", "npm"], "cpp": ["C++ compiler"]})

WINDOWS_APPS = {
    "Cursor": "Anysphere.Cursor",
    "VSCodium": "VSCodium.VSCodium",
    "Neovim": "Neovim.Neovim",
    "Vim": "Vim.Vim",
    "Obsidian": "Obsidian.Obsidian",
    "Slack": "SlackTechnologies.Slack",
    "Teams": "Microsoft.Teams",
    "Discord": "Discord.Discord",
    "Windows Terminal": "Microsoft.WindowsTerminal",
    "GitHub CLI": "GitHub.cli",

    "Python": "Python.Python.3.12",
    "VS Code": "Microsoft.VisualStudioCode",
    "Git": "Git.Git",
    "java": "EclipseAdoptium.Temurin.21.JDK",
    "Node.js": "OpenJS.NodeJS.LTS",
    "Go": "GoLang.Go",
    "CMake": "Kitware.CMake",
    "Rust": "Rustlang.Rustup",
    "Notepad++": "Notepad++.Notepad++",
    "LLVM": "LLVM.LLVM",
    "PowerShell": "Microsoft.PowerShell",
    "Sublime Text": "SublimeHQ.SublimeText.4",
    "GitHub Desktop": "GitHub.GitHubDesktop",
    "Postman": "Postman.Postman",
}
