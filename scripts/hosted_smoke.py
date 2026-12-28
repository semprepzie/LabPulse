"""Integration check for the hosted build using an ephemeral, explicitly trusted TLS certificate."""

import io
import os
import secrets
import socket
import ssl
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

import httpx


def port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return str(sock.getsockname()[1])


def wait_for(check):
    for _ in range(70):
        try:
            if check():
                return
        except httpx.TransportError:
            pass
        time.sleep(0.5)
    raise RuntimeError("Timed out waiting for " + str(check))


def test(root):
    cert = root / "cert.pem"
    key = root / "key.pem"
    subprocess.run(
        [
            "openssl",
            "req",
            "-x509",
            "-newkey",
            "rsa:2048",
            "-nodes",
            "-days",
            "1",
            "-subj",
            "/CN=localhost",
            "-addext",
            "subjectAltName=IP:127.0.0.1",
            "-keyout",
            key,
            "-out",
            cert,
        ],
        check=True,
        stderr=subprocess.DEVNULL,
    )
    server_port = port()
    url = "https://127.0.0.1:" + server_port
    pw = secrets.token_urlsafe(20)
    client = httpx.Client(
        base_url=url,
        verify=ssl.create_default_context(cafile=str(cert)),
        headers={"X-LabPulse": "faculty"},
    )

    def start():
        return subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "backend.main:app",
                "--port",
                server_port,
                "--ssl-certfile",
                cert,
                "--ssl-keyfile",
                key,
                "--timeout-graceful-shutdown",
                "3",
                "--log-level",
                "warning",
            ],
            env={
                **os.environ,
                "LAB_HOME": str(root / "data"),
                "LAB_PASSWORD": pw,
                "LAB_HOSTED": "1",
            },
        )

    def login():
        wait_for(lambda: client.get("/healthz").is_success)
        assert client.get("/api/state").status_code == 401
        res = client.post("/api/login", json={"password": pw})
        res.raise_for_status()
        assert "secure" in res.headers["set-cookie"].lower()

    def state():
        return client.get("/api/state").raise_for_status().json()

    server = start()
    agent = None
    try:
        wait_for(lambda: client.get("/join").is_success)
        response = client.get("/LabPulse-Student.pyz").raise_for_status()
        assert response.headers["cache-control"] == "no-store"
        with zipfile.ZipFile(io.BytesIO(response.content)) as launcher:
            assert launcher.read("server.txt").decode() == url
            assert "__main__.py" in launcher.namelist()
            assert not any(
                ".runtime" in f or f.startswith("backend/") for f in launcher.namelist()
            )
        login()
        student = root / "student"
        with zipfile.ZipFile(io.BytesIO(client.get("/student.zip").content)) as kit:
            assert not any(
                ".runtime" in f or f.startswith("backend/") for f in kit.namelist()
            )
            kit.extractall(student)
        code = client.post("/api/pairing", json={}).raise_for_status().json()["code"]
        # Limit trust in the generated certificate to this child process.
        bootstrap = "import certifi,runpy,sys; ca=sys.argv.pop(1);certifi.where=lambda:ca;runpy.run_module('agent.main',run_name='__main__')"
        agent = subprocess.Popen(
            [
                sys.executable,
                "-c",
                bootstrap,
                cert,
                "--server",
                url,
                "--code",
                code,
                "--root",
                root / "workspace",
                "--port",
                port(),
            ],
            cwd=student,
        )
        wait_for(lambda: state()["seats"])
        for action in ["approve", "check"]:
            client.post(
                "/api/action", json={"mode": "real", "action": action, "ids": ["PC-01"]}
            ).raise_for_status()
        wait_for(lambda: state()["passed"] == 1)
        wait_for(lambda: state()["seats"][0].get("scanned"))
        assert "Git" in state()["seats"][0]["caps"]
        assert state()["seats"][0]["apps"] is None
        server.terminate()
        server.wait()
        last = time.time()
        server = start()
        login()
        wait_for(lambda: state()["seats"][0]["seen"] > last)
        print(
            "HTTPS student kit, approval, practical validation and persistent reconnection passed"
        )
    finally:
        client.close()
        for process in [agent, server]:
            if process:
                process.terminate()
                process.wait(timeout=30)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        test(Path(directory))
