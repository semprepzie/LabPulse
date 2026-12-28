"""Fixed local reference checks. No executable text from a server or student."""

import ast
import math
import operator
import os
import platform
import shutil
import subprocess
import tempfile
import time
import venv
from pathlib import Path

from catalog import DATA, NEEDS, PACKAGES, digest

from .toolchains import commands, version


def python_path(root):
    return root / "env" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def initialise(root):
    root.mkdir(parents=True, exist_ok=True)
    if not python_path(root).exists():
        venv.create(root / "env", with_pip=True)
    if not (root / "marks.csv").exists():
        (root / "marks.csv").write_bytes(DATA)


def command(args, cwd, timeout=12):
    r = subprocess.run(
        args,
        cwd=cwd,
        env={**os.environ, "ZIG_GLOBAL_CACHE_DIR": str(cwd.parent / "zig-cache")}
        if "zig" in str(args[0])
        else None,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        errors="replace",
        timeout=timeout,
        shell=False,
        check=False,
    )
    if r.returncode:
        raise RuntimeError(r.stdout[-1200:])
    return r.stdout.strip()


def capabilities(root):
    script = "from importlib.metadata import distributions; print('\\n'.join(d.name.lower()+'='+d.version for d in distributions()))"
    versions = dict(
        row.split("=", 1)
        for row in command([python_path(root), "-I", "-c", script], root).splitlines()
        if "=" in row
    )
    return {
        "OS": platform.system() + " " + platform.release(),
        "arch": platform.machine(),
        "Python": platform.python_version(),
        **{k: versions[k] for k in PACKAGES if k in versions},
    }


def verify_package(root, name):
    if name not in PACKAGES:
        raise ValueError("Unapproved package")
    version = command(
        [python_path(root), "-I", "-c", f"import {name}; print({name}.__version__)"],
        root,
        40,
    )
    if version != PACKAGES[name]:
        raise ValueError(f"Found {version}, expected {PACKAGES[name]}")
    return version


def install(root, name, reinstall=False):
    if name not in PACKAGES:
        raise ValueError("Unapproved package")
    if shutil.disk_usage(root).free < 500_000_000:
        raise ValueError("Need 500 MB free")
    wheels = root / "wheels"
    if wheels.is_dir():
        from .wheels import verify

        verify(wheels)
    source = (
        ["--no-index", "--find-links", str(wheels)]
        if wheels.is_dir()
        else ["--index-url", "https://pypi.org/simple"]
    )
    names = [name] + (["numpy"] if name == "pandas" else [])
    command(
        [
            python_path(root),
            "-I",
            "-m",
            "pip",
            "--isolated",
            "install",
            "--only-binary=:all:",
            *(["--force-reinstall"] if reinstall else ["--upgrade"]),
            "--disable-pip-version-check",
            *source,
            *[n + "==" + PACKAGES[n] for n in names],
        ],
        root,
        180,
    )
    return "Verified imports: " + ", ".join(
        k + " " + verify_package(root, k) for k in names
    )


def reference(root, p):
    started = time.monotonic()
    stages = []

    def check(name, fn, dependent=False):
        state = "PASS"
        try:
            if dependent and any(s["state"] != "PASS" for s in stages):
                state = "SKIPPED"
                detail = "Prerequisite failed"
            else:
                detail = str(fn() or "OK")
        except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as e:
            state = "FAIL"
            detail = str(e)
        stages.append({"name": name, "state": state, "evidence": detail[-1200:]})

    def expect(ok, note):
        if not ok:
            raise ValueError(note)
        return "Verified"

    with tempfile.TemporaryDirectory(dir=root) as tmp:
        path = Path(tmp)
        out = path / "out.txt"
        py = python_path(root)

        def dataset():
            data = (root / "marks.csv").read_bytes()
            expect(data == DATA, "Unexpected dataset integrity")
            (path / "marks.csv").write_bytes(data)
            return "Verified marks.csv"

        tools = commands(root)
        for n in NEEDS[p]:
            if n == "Python":
                check(n, lambda: command([py, "-I", "--version"], path))
            elif n == "sqlite3":
                check(
                    n,
                    lambda: command(
                        [
                            py,
                            "-I",
                            "-c",
                            "import sqlite3;print(sqlite3.sqlite_version)",
                        ],
                        path,
                    ),
                )
            elif n == "marks.csv":
                check(n, dataset)
            elif n in tools:
                check(n, lambda n=n: version(n, tools[n]))
            elif n in PACKAGES:
                check(n, lambda n=n: verify_package(root, n))
            else:
                check(
                    n,
                    lambda n=n: expect(
                        bool(shutil.which("gcc" if n == "C compiler" else n)),
                        f"{n} not found",
                    ),
                )
        check(
            "Disk space",
            lambda: expect(shutil.disk_usage(root).free > 10_000_000, "Low disk"),
        )

        def execute():
            if p in ("c", "cpp"):
                source = "main.c" if p == "c" else "main.cpp"
                (path / source).write_text(
                    "#include <cstdio>\nint main(){constexpr int marks[]={12,18,20};int total=0;"
                    'for(auto n:marks)total+=n;std::printf("%d",total);}'
                    if p == "cpp"
                    else '#include <stdio.h>\nint main(void){printf("%d",12+18+20);return 0;}'
                )
                binary = path / ("main.exe" if os.name == "nt" else "main")
                command([*tools[NEEDS[p][0]], source, "-o", binary], path, 120)
                result = command([binary], path)
            elif p == "javascript":
                result = command(
                    [
                        *tools["Node.js"],
                        "-e",
                        "console.log([12,18,20].reduce((a,b)=>a+b,0))",
                    ],
                    path,
                )
            elif p == "java":
                (path / "Main.java").write_text(
                    "class Main {public static void main(String[] args){System.out.print(12+18+20);}}"
                )
                command([*tools["javac"], "Main.java"], path, 30)
                result = command([*tools["java"], "-cp", path, "Main"], path)
            else:
                sample = {
                    "python": "import csv;assert 12+18+20==50;print(sum(int(r['marks']) for r in csv.DictReader(open('marks.csv'))))",
                    "pandas": "import pandas as pd,numpy as np;print(np.sum(pd.read_csv('marks.csv')['marks']))",
                    "sqlite": "import sqlite3;db=sqlite3.connect('lab.db');db.execute('create table marks(v int)');db.executemany('insert into marks values(?)',[(12,),(18,),(20,)]);print(db.execute('select sum(v) from marks').fetchone()[0])",
                }
                result = command([py, "-I", "-c", sample[p]], path, 40)
            return result

        check("Execution", execute, True)
        result = stages[-1]["evidence"]
        check("Output file", lambda: out.write_text(result), True)
        check(
            "Verification",
            lambda: expect(out.read_text().strip() == "50", "Expected 50"),
            True,
        )
    return {"stages": stages, "ms": round(1000 * (time.monotonic() - started))}


def exercise(code):
    """Interpret a small expression grammar, never eval or exec submitted text."""
    started = time.monotonic()
    env = {}
    lines = []
    line = None
    error = message = ""
    ops = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv,
    }

    def value(n):
        if isinstance(n, ast.Constant) and type(n.value) in (int, float):
            x = n.value
        elif isinstance(n, ast.List) and all(
            isinstance(i, ast.Constant) for i in n.elts
        ):
            return [value(i) for i in n.elts]
        elif isinstance(n, ast.Name):
            if n.id not in env:
                raise NameError("Undefined variable: " + n.id)
            return env[n.id]
        elif isinstance(n, ast.BinOp) and type(n.op) in ops:
            a, b = value(n.left), value(n.right)
            if isinstance(a, list) or isinstance(b, list):
                raise TypeError("Use numeric operands")
            x = ops[type(n.op)](a, b)
        elif isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name):
            return value(n.value)[value(n.slice)]
        elif (
            isinstance(n, ast.Call)
            and isinstance(n.func, ast.Name)
            and n.func.id in ("sum", "len")
            and len(n.args) == 1
            and not n.keywords
        ):
            x = (sum if n.func.id == "sum" else len)(value(n.args[0]))
        else:
            raise ValueError(
                "Only numbers, lists, indexing, arithmetic, sum and len are supported"
            )
        if not math.isfinite(x) or abs(x) > 1e9:
            raise ValueError("Number out of range")
        return x

    try:
        if len(code) > 4000:
            raise ValueError("Exercise too large")
        tree = ast.parse(code)
        if sum(1 for _ in ast.walk(tree)) > 250:
            raise ValueError("Use at most 250 syntax nodes")
        for stmt in tree.body:
            line = stmt.lineno
            if (
                isinstance(stmt, ast.Assign)
                and len(stmt.targets) == 1
                and isinstance(stmt.targets[0], ast.Name)
            ):
                env[stmt.targets[0].id] = value(stmt.value)
            elif (
                isinstance(stmt, ast.Expr)
                and isinstance(stmt.value, ast.Call)
                and isinstance(stmt.value.func, ast.Name)
                and stmt.value.func.id == "print"
                and len(stmt.value.args) == 1
                and not stmt.value.keywords
            ):
                lines.append(str(value(stmt.value.args[0])))
            else:
                raise ValueError("Use assignment or print(expression)")
        if not lines:
            error = "Missing output"
        else:
            try:
                ok = math.isclose(float("\n".join(lines)), 50, abs_tol=1e-6, rel_tol=0)
            except ValueError:
                ok = False
            if not ok:
                error = "Incorrect output"
    except (
        ArithmeticError,
        ValueError,
        TypeError,
        IndexError,
        NameError,
        SyntaxError,
        RecursionError,
        MemoryError,
    ) as exc:
        error = type(exc).__name__
        message = str(exc)[:300]
        line = getattr(exc, "lineno", line)
    return {
        "output": "\n".join(lines)[:2000],
        "error": error,
        "message": message,
        "line": line,
        "ms": round((time.monotonic() - started) * 1000, 2),
        "hash": digest(code.encode()),
    }
