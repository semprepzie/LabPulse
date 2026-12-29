"""Isolated browser test. No Windows program or installer is executed."""

import os
import secrets
import shutil
import subprocess
import tempfile
from pathlib import Path

import httpx
from expo_smoke import free_port, wait
from playwright.sync_api import expect, sync_playwright


def run(root):
    password = secrets.token_urlsafe(26)
    port = free_port()
    url = f"http://127.0.0.1:{port}"
    server = subprocess.Popen(
        [os.getenv("APP_PYTHON", ".venv/bin/python"), "server.py", "--port", str(port)],
        env={**os.environ, "LAB_HOME": str(root), "LAB_PASSWORD": password},
    )
    try:
        c = httpx.Client(base_url=url, headers={"X-LabPulse": "faculty"})
        wait(lambda: c.get("/healthz").is_success)
        c.post("/api/login", json={"password": password}).raise_for_status()
        code = c.post("/api/pairing").json()["code"]
        pc = c.post(
            "/api/register", json={"code": code, "installation": secrets.token_hex(20)}
        ).json()
        h = {"Authorization": "Bearer " + pc["token"]}
        c.post(
            "/api/action", json={"action": "approve", "ids": [pc["id"]], "mode": "real"}
        ).raise_for_status()
        caps = {
            "Client": "Windows",
            "OS": "Windows",
            "WinGet": "Installed",
            "VS Code": "Missing",
            "java": "17.0.12",
            "Git": "2.1",
            "update.Git": "2.2",
        }

        def beat(seq):
            return (
                c.post(
                    "/api/heartbeat",
                    headers=h,
                    json={
                        "seq": seq,
                        "caps": caps,
                        "allows_install": False,
                        "metrics": {
                            "cpu": 4,
                            "ram": 22,
                            "free": 12,
                            "disk": 20,
                            "uptime": 120,
                            "available": 8,
                        },
                    },
                )
                .raise_for_status()
                .json()["task"]
            )

        with sync_playwright() as pw:
            b = pw.chromium.launch(executable_path=shutil.which("chromium"))
            page = b.new_page()
            page.goto(url + "/join")
            with page.expect_download() as d:
                page.get_by_text("Download for Windows").click()
            assert (
                d.value.path().read_bytes() == Path("LabPulse-Student.exe").read_bytes()
            )
            page.goto(url)
            page.fill("input", password)
            page.locator("form button").click()
            page.locator(".switch").get_by_text("Real", exact=True).click()
            page.on("dialog", lambda d: d.accept())
            page.locator("aside").get_by_text("Software Distribution").click()
            beat(1)
            page.get_by_text("Select all", exact=True).click()
            for i, (label, action, value) in enumerate(
                [("Install", "app_install", "VS Code"), ("Update", "app_update", "Git")]
            ):
                page.get_by_label("Windows application").select_option(value)
                button = page.get_by_text(label + " on 1 eligible")
                expect(button).to_be_enabled(timeout=9000)
                button.click()
                wait(
                    lambda action=action: any(
                        j["kind"] == action for j in c.get("/api/state").json()["jobs"]
                    )
                )
                job = beat(i + 2)
                assert job["kind"] == action and job["payload"] == {"package": value}
                c.post(
                    "/api/result",
                    headers=h,
                    json={
                        "id": job["id"],
                        "ok": False,
                        "detail": "Declined by test double",
                    },
                ).raise_for_status()
            b.close()
            print(
                "Windows download, install/update requests and declined results passed"
            )
    finally:
        server.terminate()
        server.wait()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        run(Path(folder))
