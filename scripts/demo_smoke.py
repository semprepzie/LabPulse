"""Check the just-built demo from a clean extraction using the current Python."""

import os
import secrets
import socket
import ssl
import subprocess
import sys
import tempfile
import time
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import httpx
from demo_bundle import ROOT


def available_port():
    for _ in range(40):
        with socket.socket() as first, socket.socket() as second:
            first.bind(("127.0.0.1", 0))
            port = first.getsockname()[1]
            if port == 65535:
                continue
            try:
                second.bind(("0.0.0.0", port + 1))
            except OSError:
                continue
            return port
    raise RuntimeError("No adjacent ports available")


def check(directory):
    with ZipFile(ROOT.parent / "LabPulse-Faculty-Demo.zip") as kit:
        assert kit.testzip() is None
        assert not any(
            ".runtime" in name or name.endswith((".key", ".sqlite3", ".env"))
            for name in kit.namelist()
        )
        kit.extractall(directory)
    root = Path(directory) / "LabPulse"
    port = available_port()
    password = secrets.token_urlsafe(20)
    process = subprocess.Popen(
        [sys.executable, "server.py", "--demo", "--port", str(port)],
        cwd=root,
        env={
            **os.environ,
            "LAB_PASSWORD": password,
            "LAB_HOME": ".runtime",
            "LAB_POSTGRES_URL": "",
            "RENDER": "",
            "LAB_HOSTED": "",
        },
    )
    try:
        with httpx.Client(
            base_url=f"http://127.0.0.1:{port}",
            trust_env=False,
            headers={"X-LabPulse": "faculty"},
        ) as faculty:
            for _ in range(100):
                assert process.poll() is None
                try:
                    if faculty.get("/healthz").text == "ok":
                        break
                except httpx.ConnectError:
                    pass
                time.sleep(0.1)
            else:
                raise TimeoutError("Demo startup timeout")
            for page in ("/", "/join"):
                faculty.get(page).raise_for_status()
            assert (
                faculty.get("/LabPulse-Student.exe").content
                == (root / "LabPulse-Student.exe").read_bytes()
            )
            for download in (
                "LabPulse.vsix",
                "LabPulse-Browser.zip",
                "LabPulse-Student.pyz",
                "student.zip",
            ):
                with ZipFile(
                    BytesIO(faculty.get("/" + download).raise_for_status().content)
                ) as kit:
                    assert kit.testzip() is None
            faculty.post("/api/login", json={"password": password}).raise_for_status()
            profiles = (
                faculty.get("/api/state").raise_for_status().json()["lanProfiles"]
            )
            profile = next(
                p for p in profiles if p["server"] == f"https://127.0.0.1:{port + 1}"
            )
            code = faculty.post("/api/pairing").raise_for_status().json()["code"]
            context = ssl.create_default_context(cadata=profile["certificate"])
            with httpx.Client(
                base_url=profile["server"], verify=context, trust_env=False
            ) as student:
                assert student.get("/api/state").status_code == 404
                assert student.post("/api/login").status_code == 404
                payload = {"code": code, "installation": secrets.token_hex(20)}
                device = (
                    student.post("/api/register", json=payload)
                    .raise_for_status()
                    .json()
                )
                assert device["id"] == "PC-01"
                assert student.post("/api/register", json=payload).status_code == 403
                faculty.post(
                    "/api/action",
                    json={"mode": "real", "action": "approve", "ids": [device["id"]]},
                ).raise_for_status()
        print(
            "Extracted demo, downloads, TLS pairing, single-use code and route isolation passed"
        )
    finally:
        process.terminate()
        try:
            process.wait(8)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
            raise


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        check(temp)
