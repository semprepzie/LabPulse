"""Download through Chromium, run in a clean user profile, pair and validate."""

import json
import os
import secrets
import shutil
import signal
import subprocess
import tempfile
import time
from pathlib import Path
from zipfile import ZipFile

import httpx
from expo_smoke import free_port, wait
from playwright.sync_api import sync_playwright


def test(root):
    port = free_port()
    url = f"http://127.0.0.1:{port}"
    password = secrets.token_urlsafe(22)
    server = subprocess.Popen(
        [
            os.environ.get("APP_PYTHON", ".venv/bin/python"),
            "server.py",
            "--port",
            str(port),
        ],
        env={**os.environ, "LAB_PASSWORD": password, "LAB_HOME": str(root / "server")},
    )
    agent = None
    try:
        client = httpx.Client(base_url=url, headers={"X-LabPulse": "faculty"})
        wait(lambda: client.get("/healthz").is_success)
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
            page = browser.new_page(viewport={"width": 375, "height": 720})
            page.goto(url)
            page.get_by_text("Student setup instructions").click()
            page.get_by_text("Connect your laptop").wait_for()
            assert page.title() == "LabPulse Student"
            assert not page.locator('input[type="password"]').count()
            assert page.url == url + "/join"
            assert page.evaluate("document.body.scrollWidth <= innerWidth")
            page.get_by_text("Python client and manual setup").click()
            with page.expect_download() as download:
                page.get_by_text("Download Python client").click()
            file = root / download.value.suggested_filename
            download.value.save_as(file)
            browser.close()
        with ZipFile(file) as bundle:
            assert bundle.read("server.txt").decode() == url
            assert bundle.testzip() is None
        client.post("/api/login", json={"password": password}).raise_for_status()
        # Simulate a saved laptop registration after the free server lost SQLite.
        reset = os.getenv("TEST_FREE_RESET") == "1"
        if reset:
            home = root / ".labpulse"
            home.mkdir()
            (home / "config.json").write_text(
                json.dumps({"server": os.getenv("OLD_SERVER", url), "token": "expired"})
            )
        agent = subprocess.Popen(
            ["python3", file],
            stdin=subprocess.PIPE,
            text=True,
            env={**os.environ, "HOME": str(root)},
            start_new_session=True,
        )
        agent.stdin.write("PAIR\n" if reset else "y\n")
        agent.stdin.flush()
        for _ in range(180):
            assert agent.poll() is None
            if (root / ".labpulse/client/runtime/installed").exists():
                break
            time.sleep(1)
        code = client.post("/api/pairing").raise_for_status().json()["code"]
        agent.stdin.write(code + "\n")
        agent.stdin.flush()

        def state():
            return client.get("/api/state").raise_for_status().json()

        wait(lambda: state()["seats"])
        for action in ("approve", "check"):
            client.post(
                "/api/action", json={"mode": "real", "action": action, "ids": ["PC-01"]}
            ).raise_for_status()
        wait(lambda: state()["passed"] == 1)
        print("Download, clean setup, pairing and validation passed")
    finally:
        if agent and agent.poll() is None:
            os.killpg(agent.pid, signal.SIGTERM)
            agent.wait()
        server.terminate()
        server.wait()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        test(Path(tmp))
