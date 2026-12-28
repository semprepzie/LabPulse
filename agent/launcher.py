"""Entry point for the downloadable LabPulse student Python application."""

import hashlib
import json
import os
import subprocess
import sys
import venv
from pathlib import Path
from zipfile import ZipFile


def main():
    if sys.version_info < (3, 11):  # noqa: UP036 - downloaded file may run on older Python
        raise RuntimeError("Install Python 3.12 with Tcl/Tk and the Python launcher.")
    archive = Path(sys.argv[0]).resolve()
    home = Path.home() / ".labpulse"
    client = home / "client"
    key = hashlib.sha256(archive.read_bytes()).hexdigest()[:20]
    app = client / key
    env = client / "runtime"
    python = env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    with ZipFile(archive) as bundle:
        server = bundle.read("server.txt").decode()
        print("LabPulse Student | Connect this laptop")
        print("Remote dashboard:", server)
        print("Use a student pairing code. No faculty password is needed.")
        print("This installs the student client in", client)
        print(
            "While connected, the client shares computer health and lab tool versions."
        )
        config = home / "config.json"
        previous = json.loads(config.read_text())["server"] if config.exists() else None
        if previous and previous.rstrip("/") != server:
            print("This laptop was paired with", previous)
            choice = (
                input(
                    "Type PAIR to switch this laptop to the dashboard above, or Enter to cancel: "
                )
                .strip()
                .lower()
            )
            if choice != "pair":
                return
        else:
            if previous:
                print("Type PAIR instead of y if your registration expired.")
            choice = input("Connect as a STUDENT? [y/N] ").strip().lower()
            if choice not in ("y", "pair"):
                return
        app.mkdir(parents=True, exist_ok=True)
        bundle.extractall(app)
    if not python.exists():
        venv.create(env, with_pip=True)
    marker = env / "installed"
    if not marker.exists() or marker.read_text() != key:
        subprocess.run(
            [
                python,
                "-I",
                "-m",
                "pip",
                "install",
                "--only-binary=:all:",
                "-r",
                "agent/requirements.txt",
            ],
            cwd=app,
            check=True,
        )
        marker.write_text(key)
    args = [python, "-m", "agent.main", "--server", server]
    if choice == "pair":
        args.append("--pair")
    if os.name == "nt":
        args.append("--panel")
    subprocess.run(args, cwd=app, check=True)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except (
        KeyError,
        OSError,
        RuntimeError,
        ValueError,
        subprocess.SubprocessError,
    ) as exc:
        print("LabPulse could not start.", exc)
        input("Press Enter to close.")
        sys.exit(1)
