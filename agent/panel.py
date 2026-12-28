"""Student-controlled status window. The agent has no remote desktop interface."""

import os
import subprocess
import tkinter as tk
from tkinter import messagebox

from .practical import python_path
from .toolchains import terminal_env


def open_terminal(root):
    # Only a local button may open this terminal. No task payload is accepted.
    work = root / "work"
    work.mkdir(exist_ok=True)
    subprocess.Popen(
        [os.path.join(os.environ["SystemRoot"], "System32", "cmd.exe"), "/d"],
        creationflags=subprocess.CREATE_NEW_CONSOLE,
        cwd=work,
        env=terminal_env(root, python_path(root)),
    )


def panel(client):
    win = tk.Tk()
    win.title("LabPulse • Student laptop")
    win.configure(bg="#f4f7fb")
    win.resizable(False, False)
    win.protocol("WM_DELETE_WINDOW", win.destroy)

    def label(text, size=10, bold=False, color="#173054", bg="#f4f7fb"):
        item = tk.Label(
            win,
            text=text,
            bg=bg,
            fg=color,
            font=("Segoe UI", size, "bold" if bold else "normal"),
            justify="left",
            anchor="w",
            wraplength=390,
            padx=18,
            pady=6,
        )
        item.pack(fill="x")
        return item

    label("LabPulse    /    " + client.info["id"], 15, True, "white", "#102442")
    label(client.config["server"], 9, False, "#c4d7f4", "#102442")
    status = label("Connecting…", 12, True, "#047862")
    label(
        "Minimize this panel and work normally. While connected, faculty receive machine resource totals, approved tool versions and lab check results. No screen or keystroke capture."
    )
    activity = label("Waiting for faculty approval", 10, True)
    notice = label("")

    def switch(title, attr):
        enabled = tk.BooleanVar(value=getattr(client, attr))
        tk.Checkbutton(
            win,
            text=title,
            bg="#f4f7fb",
            font=("Segoe UI", 10),
            variable=enabled,
            anchor="w",
            padx=15,
            command=lambda: setattr(client, attr, enabled.get()),
        ).pack(fill="x")

    switch("Share running lab apps and memory usage", "share_apps")
    switch("Allow approved installs in the LabPulse folder", "allow")
    apps = label("", 9)
    label(
        "Permission changes affect new tasks. Closing this window stops monitoring.", 9
    )
    controls = tk.Frame(win, bg="#f4f7fb")
    controls.pack(padx=16, pady=16)
    if os.name == "nt":
        tk.Button(
            controls,
            text="Open lab terminal",
            command=lambda: open_terminal(client.root),
            padx=8,
            pady=4,
        ).pack(side="left", padx=6)
    tk.Button(
        controls, text="Disconnect and exit", command=win.destroy, padx=8, pady=4
    ).pack(side="left", padx=6)

    def update():
        info = client.info
        status.configure(
            text=info["message"], fg="#08775f" if info["online"] else "#af5603"
        )
        activity.configure(
            text=client.busy or client.last_task or "Ready for lab checks"
        )
        notice.configure(text=info.get("notice", ""))
        apps.configure(
            text=(
                "Shared apps: "
                + (", ".join(a["name"] for a in client.apps) or "None detected")
            )
            if client.share_apps
            else "App sharing is off"
        )
        task = client.pending
        if task and client.choice is None:
            accepted = messagebox.askyesno(
                "Workspace recovery",
                "Restore the saved exercise for "
                + task["payload"]["alias"]
                + " into a new LabPulse folder?",
            )
            client.choice = (task["id"], "accept" if accepted else "decline")
        win.after(700, update)

    update()
    win.mainloop()
