"""Locally defined, isolated developer tool bundles. No server-supplied URLs or arguments."""

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import httpx

from catalog import TOOLS, digest

WHEELS = {"node": "nodejs-wheel", "zig": "ziglang", "jdk": "jdk4py"}
ECJ = "https://repo.maven.apache.org/maven2/org/eclipse/jdt/ecj/3.39.0/ecj-3.39.0.jar"
ECJ_HASH = "01f5a92ac19bb2b3bf85e295a68f2c73c264369109158b566ce9b490af982948"
WIN = os.name == "nt"
EXE = ".exe" if WIN else ""


def managed(root, name):
    """Expose only bundles that were verified before activation."""
    directory = root / "tools" / name
    return directory if (directory / ".ready").is_file() else None


def binaries(directory, name):
    if name == "node":
        home = directory / "nodejs_wheel"
        node = home / ("node.exe" if WIN else "bin/node")
        npm = home / "lib/node_modules/npm/bin/npm-cli.js"
        return {"Node.js": [node], "npm": [node, npm]}
    if name == "jdk":
        java = directory / "jdk4py/java-runtime/bin" / ("java" + EXE)
        return {
            "java": [java],
            "javac": [java, "-jar", directory / "ecj.jar", "-21", "-proc:none"],
        }
    zig = directory / "ziglang" / ("zig" + EXE)
    return {"C compiler": [zig, "cc"], "C++ compiler": [zig, "c++"]}


def java_command(name):
    exe = name + (".exe" if WIN else "")
    home = os.environ.get("JAVA_HOME")
    if home and (Path(home) / "bin" / exe).is_file():
        return str(Path(home) / "bin" / exe)
    found = shutil.which(name)
    if found:
        return found
    if WIN:
        for env in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA", "USERPROFILE"):
            base = os.environ.get(env)
            if not base:
                continue
            for vendor in (
                "Java",
                "Eclipse Adoptium",
                "Microsoft",
                "Amazon Corretto",
                "BellSoft",
                "Zulu",
                ".jdks",
                "Programs/Eclipse Adoptium",
            ):
                for candidate in sorted(
                    (Path(base) / vendor).glob("*/bin/" + exe), reverse=True
                ):
                    if candidate.is_file():
                        return str(candidate)
    return None


def commands(root):
    runtime = java_command("java") or "java"
    compiler = java_command("javac")
    javac = (
        [compiler]
        if compiler
        else [runtime, "-m", "jdk.compiler/com.sun.tools.javac.Main"]
    )
    result = {
        "C compiler": ["gcc"],
        "C++ compiler": ["g++"],
        "java": [runtime],
        "javac": javac,
        "Node.js": ["node"],
        "npm": ["npm"],
        "Git": ["git"],
        "Go": ["go"],
        "Rust": ["rustc"],
        "CMake": ["cmake"],
        "SQLite CLI": ["sqlite3"],
        ".NET": ["dotnet"],
        "PHP": ["php"],
        "Ruby": ["ruby"],
        "PostgreSQL client": ["psql"],
        "MySQL client": ["mysql"],
        "R": ["Rscript"],
        "Maven": ["mvn"],
        "Docker CLI": ["docker"],
        "VS Code": ["code"],
    }
    if WIN:
        # CreateProcess needs the full .cmd filename for these PATH shims.
        for label in ("npm", "Maven", "VS Code"):
            command = result[label][0]
            result[label] = [shutil.which(command) or command]
        for label, rel in {
            "VS Code": "Microsoft VS Code/bin/code.cmd",
            "Git": "Git/cmd/git.exe",
            "Node.js": "nodejs/node.exe",
            "npm": "nodejs/npm.cmd",
            "CMake": "CMake/bin/cmake.exe",
            "Go": "Go/bin/go.exe",
            ".NET": "dotnet/dotnet.exe",
        }.items():
            if shutil.which(result[label][0]):
                continue
            for env, prefix in (("ProgramFiles", ""), ("LOCALAPPDATA", "Programs")):
                base = os.getenv(env)
                if base and (path := Path(base) / prefix / rel).is_file():
                    result[label] = [str(path)]
                    break
    for name in TOOLS:
        path = managed(root, name)
        if path:
            result.update(binaries(path, name))
    return result


def version(name, args):
    flag = {"java": "-version", "javac": "-version", "Go": "version"}.get(
        name, "--version"
    )
    with tempfile.TemporaryDirectory() as tmp:
        response = subprocess.run(
            [*args, flag],
            cwd=tmp,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=10,
            check=True,
            shell=False,
            creationflags=subprocess.CREATE_NO_WINDOW if WIN else 0,
        )
    # Limit reporting to the banner, without file paths or environment output.
    for line in (response.stdout or response.stderr).splitlines():
        if line.strip():
            return line.strip()[:96]
    raise ValueError("No version reported")


def provision(root, python, name):
    if name not in WHEELS:
        raise ValueError("Unapproved toolchain")
    if shutil.disk_usage(root).free < 1_500_000_000:
        raise ValueError("Need 1.5 GB free")
    tools = root / "tools"
    tools.mkdir(exist_ok=True)
    target = tools / name
    with tempfile.TemporaryDirectory(dir=tools) as tmp:
        staging = Path(tmp) / "bundle"
        package = WHEELS[name] + "==" + TOOLS[name]
        run = subprocess.run(
            [
                python,
                "-I",
                "-m",
                "pip",
                "--isolated",
                "install",
                "--disable-pip-version-check",
                "--only-binary=:all:",
                "--index-url",
                "https://pypi.org/simple",
                "--target",
                staging,
                package,
            ],
            cwd=root,
            timeout=300,
            capture_output=True,
            check=False,
            shell=False,
        )
        if run.returncode:
            raise ValueError(
                f"Download failed for {package}. Check PyPI access, architecture and free space."
            )
        if WIN and name == "node":
            # This wheel ships npm under lib and has no launcher next to node.exe.
            (staging / "nodejs_wheel/npm.cmd").write_text(
                r'@"%~dp0node.exe" "%~dp0lib\node_modules\npm\bin\npm-cli.js" %*'
                + "\n",
                encoding="ascii",
            )
        if name == "jdk":
            jar = httpx.get(ECJ, timeout=45).raise_for_status().content
            if digest(jar) != ECJ_HASH:
                raise ValueError("Java compiler integrity check failed")
            (staging / "ecj.jar").write_bytes(jar)
        versions = [
            version(label, args) for label, args in binaries(staging, name).items()
        ]
        (staging / ".ready").write_text(TOOLS[name])
        backup = Path(tmp) / "previous"
        if target.exists():
            target.rename(backup)
        try:
            staging.rename(target)
        except OSError:
            if backup.exists():
                backup.rename(target)
            raise
    return "Verified " + " · ".join(versions)


def terminal_env(root, python):
    """Environment for a terminal opened by the student, never by a faculty job."""
    env = os.environ.copy()
    folders = [python.parent]
    for tool in TOOLS:
        path = managed(root, tool)
        if path:
            first = next(iter(binaries(path, tool).values()))[0]
            folders.append(first.parent)
            if tool == "jdk":
                env["JAVA_HOME"] = str(first.parent.parent)
                env["LABPULSE_ECJ"] = str(path / "ecj.jar")
    env["VIRTUAL_ENV"] = str(root / "env")
    env["PATH"] = os.pathsep.join([*(str(p) for p in folders), env.get("PATH", "")])
    return env
