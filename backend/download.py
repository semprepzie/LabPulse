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


def editor_extension():
    """Serve the same small offline extension on local and hosted builds."""
    output = BytesIO()
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        archive.writestr(
            "[Content_Types].xml",
            """<?xml version="1.0" encoding="utf-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="json" ContentType="application/json"/>
<Default Extension="js" ContentType="application/javascript"/>
<Default Extension="vsixmanifest" ContentType="text/xml"/>
</Types>""",
        )
        archive.writestr(
            "extension.vsixmanifest",
            """<?xml version="1.0" encoding="utf-8"?>
<PackageManifest Version="2.0.0" xmlns="http://schemas.microsoft.com/developer/vsx-schema/2011">
<Metadata>
<Identity Language="en-US" Id="labpulse" Version="1.1.0" Publisher="LabPulse"/>
<DisplayName>LabPulse Student</DisplayName>
<Description xml:space="preserve">Share results of student-initiated runs.</Description>
<Properties><Property Id="Microsoft.VisualStudio.Code.Engine" Value="^1.85.0"/></Properties>
</Metadata>
<Installation><InstallationTarget Id="Microsoft.VisualStudio.Code"/></Installation>
<Dependencies/>
<Assets><Asset Type="Microsoft.VisualStudio.Code.Manifest" Path="extension/package.json" Addressable="true"/></Assets>
</PackageManifest>""",
        )
        for name in ("package.json", "extension.js"):
            archive.write(Path("editor") / name, "extension/" + name)
    return output.getvalue()


def browser_extension():
    output = BytesIO()
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        for name in ("manifest.json", "open.js", "panel.html", "panel.js"):
            archive.write(Path("browser") / name, name)
    return output.getvalue()
