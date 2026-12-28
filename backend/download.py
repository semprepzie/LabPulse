"""Package only public student-side files and the production editor."""

from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


def student_bundle():
    files = [
        "catalog.py",
        "setup_student.bat",
        "start_student.bat",
        "agent/__init__.py",
        "agent/main.py",
        "agent/monitor.py",
        "agent/toolchains.py",
        "agent/panel.py",
        "agent/files.py",
        "agent/practical.py",
        "agent/wheels.py",
        "agent/requirements.txt",
        "frontend/dist/student.html",
        "frontend/INTER-LICENSE.txt",
        "frontend/LUCIDE-LICENSE.txt",
    ]
    assets = Path("frontend/dist/assets")
    for pattern in (
        "student-*.js",
        "play-*.js",
        "shared-*.js",
        "shared-*.css",
        "inter-*.woff2",
    ):
        files.extend(str(f) for f in assets.glob(pattern))
    output = BytesIO()
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        for name in files:
            archive.write(name)
        archive.writestr(
            "START-HERE.txt",
            """Install Python 3.12 with PATH enabled and Tcl/Tk included.
Extract this entire folder. Run setup_student.bat once, then start_student.bat.
Upgrading? Stop the old client, extract to a new folder, and keep your .labpulse folder.
For a new registration enter the trusted faculty HTTPS address and your own one-use code.
Wait for approval, then minimize the panel. Close it to stop.
Enable approved installs or lab app reporting only if you agree.
Use Open lab terminal for managed tools. Reopen it after installs.
For the optional exercise, first exit the panel, then run .venv\\Scripts\\python.exe -m agent.main --editor.
Linux/macOS: python3 -m venv .venv
.venv/bin/python -m pip install -r agent/requirements.txt
.venv/bin/python -m agent.main
""",
        )
    return output.getvalue()


def student_launcher(server):
    """Build a reproducible zipapp without credentials or a pairing code."""
    from zipfile import ZipInfo

    output = BytesIO()
    with ZipFile(BytesIO(student_bundle())) as kit, ZipFile(output, "w") as app:

        def add(name, content):
            app.writestr(ZipInfo(name), content, compress_type=ZIP_DEFLATED)

        add("__main__.py", Path("agent/launcher.py").read_bytes())
        add("server.txt", server)
        for name in sorted(kit.namelist()):
            add(name, kit.read(name))
    return output.getvalue()
