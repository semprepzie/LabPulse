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
        "agent/files.py",
        "agent/practical.py",
        "agent/wheels.py",
        "agent/requirements.txt",
        "frontend/dist/student.html",
        "frontend/INTER-LICENSE.txt",
        "frontend/LUCIDE-LICENSE.txt",
    ]
    assets = Path("frontend/dist/assets")
    for pattern in ("student-*.js", "shared-*.js", "shared-*.css", "inter-*.woff2"):
        files.extend(str(f) for f in assets.glob(pattern))
    output = BytesIO()
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        for name in files:
            archive.write(name)
        archive.writestr(
            "START-HERE.txt",
            """Install Python 3.12 with PATH enabled.
Extract this entire folder. Run setup_student.bat once, then start_student.bat.
Enter the trusted faculty HTTPS address and your own one-use code.
Wait for faculty approval. Keep the console open. Ctrl+C stops the agent.
Linux/macOS: python3 -m venv .venv
.venv/bin/python -m pip install -r agent/requirements.txt
.venv/bin/python -m agent.main
""",
        )
    return output.getvalue()
