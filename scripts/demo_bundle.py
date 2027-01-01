"""Package a built Windows demo without local databases, credentials or profiles."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
FILES = [
    "server.py",
    "catalog.py",
    "start_demo.bat",
    "setup_student.bat",
    "start_student.bat",
    "README.md",
    "LabPulse-Student.exe",
    "backend/requirements.txt",
    "agent/requirements.txt",
    "editor/package.json",
    "editor/extension.js",
    "browser/manifest.json",
    "browser/open.js",
    "browser/panel.html",
    "browser/panel.js",
    "frontend/INTER-LICENSE.txt",
    "frontend/LUCIDE-LICENSE.txt",
    "frontend/dist/index.html",
    "frontend/dist/join.html",
    "frontend/dist/student.html",
]
START = """LabPulse local classroom demo for Windows 10/11 x64

1. Extract the entire kit on the faculty computer. Install Python 3.12 with PATH
   enabled on this computer. First setup needs internet to download dependencies.
2. Run start_demo.bat. Save the first login password from the console.
   Keep the console open. Sign in at http://127.0.0.1:3000 on this PC.
3. Open Real > Computers > Device Registration. Save the LAN profile for your
   Wi-Fi or Ethernet address. Choose This PC only for a one-computer demo.
   Use a trusted private network. Allow inbound TCP 3001 on that network only.
4. Give each student just LabPulse-Student.exe and the downloaded LAN profile
   by a trusted transfer. Never share the faculty folder or its .runtime files.
   On each student PC open the app, choose LAN profile, and verify the address.
   Generate a new code on the faculty PC, enter it in the app and click Connect.
   Approve that computer on the faculty dashboard. Repeat with a new code per PC.
5. Try Messages. Optional extensions are available on the faculty PC at
   http://127.0.0.1:3000/join. Transfer them alongside the app if needed.
   See README.md for the software, VS Code and browser sharing controls.

Use the same folder for future sessions. If the faculty network address changes,
export a fresh profile. No Render login or public server is needed.
"""


def build():
    paths = [ROOT / item for item in FILES]
    for pattern in [
        "backend/*.py",
        "agent/*.py",
        "simulator/*.py",
        "frontend/dist/assets/*.js",
        "frontend/dist/assets/*.css",
        "frontend/dist/assets/*.woff2",
    ]:
        matches = sorted(ROOT.glob(pattern))
        if not matches:
            raise FileNotFoundError(pattern)
        paths.extend(matches)
    output = ROOT.parent / "LabPulse-Faculty-Demo.zip"
    with ZipFile(output, "w", ZIP_DEFLATED) as kit:
        for path in paths:
            kit.write(path, "LabPulse/" + path.relative_to(ROOT).as_posix())
        kit.writestr("LabPulse/START-HERE.txt", START.replace("\n", "\r\n"))
    print(output)


if __name__ == "__main__":
    build()
