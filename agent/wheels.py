"""Build a portable wheel folder on a trusted, matching faculty machine."""

import argparse
import hashlib
import json
import platform
import subprocess
import sys
import sysconfig
from pathlib import Path

from catalog import PACKAGES


def tag():
    return [sys.implementation.cache_tag, sysconfig.get_platform(), platform.machine()]


def hashes(folder):
    output = {}
    for file in sorted(folder.glob("*.whl")):
        with file.open("rb") as f:
            output[file.name] = hashlib.file_digest(f, "sha256").hexdigest()
    return output


def verify(folder):
    manifest = json.loads((folder / "manifest.json").read_text())
    if manifest["platform"] != tag():
        raise ValueError("Different Python or platform; recreate the wheel folder")
    if not manifest["files"] or hashes(folder) != manifest["files"]:
        raise ValueError(
            "Wheel integrity error or missing dependency; copy the original cache again"
        )
    return sum(f.stat().st_size for f in folder.glob("*.whl"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("packages", nargs="+", choices=list(PACKAGES))
    args = parser.parse_args()
    folder = args.folder.resolve()
    folder.mkdir(exist_ok=True, parents=True)
    if any(folder.iterdir()):
        verify(folder)
    names = set(args.packages)
    if "pandas" in names:
        names.add("numpy")
    subprocess.run(
        [
            sys.executable,
            "-I",
            "-m",
            "pip",
            "--isolated",
            "download",
            "--only-binary=:all:",
            "--dest",
            str(folder),
            *[n + "==" + PACKAGES[n] for n in sorted(names)],
        ],
        check=True,
        timeout=250,
    )
    files = hashes(folder)
    (folder / "manifest.json").write_text(
        json.dumps({"platform": tag(), "files": files}, indent=2)
    )
    print(verify(folder), "bytes", *files)


if __name__ == "__main__":
    main()
