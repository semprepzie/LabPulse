"""Isolated browser test. No Windows program or installer is executed."""

import os
import secrets
import shutil
import subprocess
import tempfile
import time
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import httpx
from expo_smoke import free_port, wait
from playwright.sync_api import expect, sync_playwright
from websockets.sync.client import connect


def run(root):
    password = secrets.token_urlsafe(26)
    port = free_port()
    url = f"http://127.0.0.1:{port}"
    server = subprocess.Popen(
        [os.getenv("APP_PYTHON", ".venv/bin/python"), "server.py", "--port", str(port)],
        env={
            **os.environ,
            "LAB_POSTGRES_URL": "",
            "LAB_HOME": str(root),
            "LAB_PASSWORD": password,
        },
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
            "managed.Git": "Git.Git",
        }

        def beat(seq):
            return (
                c.post(
                    "/api/heartbeat",
                    headers=h,
                    json={
                        "seq": seq,
                        "caps": caps,
                        "auto_setup": seq >= 2,
                        "browser": ["MDN", "Other tab"],
                        "editor": [
                            {
                                "name": "example.py",
                                "errors": 1,
                                "line": 7,
                                "issue": "Unknown name",
                                "active": True,
                            }
                        ],
                        "allows_install": False,
                        "environment": {"JAVA_HOME": "Ready"},
                        "apps": [{"name": "VS Code", "instances": 1, "mb": 140}],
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
            page.get_by_text("Optional VS Code run reports").click()
            with page.expect_download() as extension:
                page.get_by_text("Download LabPulse for VS Code").click()
            with ZipFile(extension.value.path()) as archive:
                assert (
                    archive.read("extension/extension.js")
                    == Path("editor/extension.js").read_bytes()
                )
                assert "extension.vsixmanifest" in archive.namelist()
            with ZipFile(BytesIO(c.get("/LabPulse-Browser.zip").content)) as archive:
                assert set(archive.namelist()) == {
                    "panel.html",
                    "panel.js",
                    "manifest.json",
                    "open.js",
                }
            page.goto(url)
            page.fill("input", password)
            page.locator("form button").click()
            page.locator(".switch").get_by_text("Real", exact=True).click()
            page.on("dialog", lambda d: d.accept())
            page.locator("aside").get_by_text("Software & files").click()
            beat(1)
            socket = connect(
                url.replace("http", "ws") + "/device-live",
                additional_headers=h,
                proxy=None,
            )
            assert (
                c.post(
                    "/api/action",
                    json={
                        "action": "app_remove",
                        "value": "java",
                        "mode": "real",
                        "confirmed": True,
                        "ids": [pc["id"]],
                    },
                ).status_code
                == 400
            )
            assert (
                c.post(
                    "/api/action",
                    json={
                        "mode": "real",
                        "ids": [pc["id"]],
                        "action": "app_install",
                        "value": "VS Code",
                        "confirmed": True,
                        "automatic": True,
                    },
                ).status_code
                == 400
            )
            page.get_by_text("Select all", exact=True).click()
            for i, (label, action, value) in enumerate(
                [
                    ("Install", "app_install", "VS Code"),
                    ("Update", "app_update", "Git"),
                    ("Uninstall", "app_remove", "Git"),
                ]
            ):
                page.get_by_label("Windows application").select_option(value)
                if i == 1:
                    page.get_by_label("Automatic setup", exact=False).check()
                button = page.get_by_text(label + " on 1 eligible")
                expect(button).to_be_enabled(timeout=9000)
                start = time.monotonic()
                button.click()
                assert socket.recv(timeout=2) == "wake"
                print(
                    "Click to device notification (ms)",
                    round(1000 * (time.monotonic() - start)),
                )
                wait(
                    lambda action=action: any(
                        j["kind"] == action for j in c.get("/api/state").json()["jobs"]
                    )
                )
                job = beat(i + 2)
                assert job["kind"] == action and job["payload"] == {
                    "package": value,
                    **({"automatic": True} if i == 1 else {}),
                }
                c.post(
                    "/api/result",
                    headers=h,
                    json={
                        "id": job["id"],
                        "ok": False,
                        "detail": "Declined by test double",
                    },
                ).raise_for_status()
            # Help is bound to the active practical, session and device token.
            state = c.get("/api/state").json()
            details = {
                "kind": "help",
                "practical": state["practical"],
                "session": state["start"],
                "text": "Which line should I change?",
            }
            c.post("/api/student", headers=h, json=details).raise_for_status()
            page.locator("aside").get_by_text("Students", exact=True).click()
            expect(page.get_by_text(details["text"])).to_be_visible()
            page.get_by_label("Message " + pc["id"]).fill(
                "Check the variable on line 7."
            )
            page.get_by_text("Send reply", exact=True).click()
            assert socket.recv(timeout=3) == "wake"
            assert beat(5) is None
            assert (
                c.get("/api/state").json()["seats"][0]["messages"][-1]["author"]
                == "Faculty"
            )
            socket.close()
            page.locator("aside").get_by_text("Computers", exact=True).click()
            page.locator(".pc").first.click()
            expect(
                page.get_by_text("Unknown name · line 7", exact=False).last
            ).to_be_visible()
            expect(page.get_by_text("2. Other tab", exact=True).last).to_be_visible()
            page.get_by_text("Environment checks").last.click()
            expect(page.get_by_text("JAVA_HOME", exact=True).last).to_be_visible()
            for status in ["Running", "Passed", "Failed", "Review"]:
                data = {"status": status, "name": "example.py", "source": "VS Code"}
                if status == "Review":
                    data.update(code="print(missing)", error="NameError: missing")
                start = time.monotonic()
                c.post("/api/lab-run", headers=h, json=data).raise_for_status()
                expect(page.locator(".run-summary").last).to_contain_text(
                    status, timeout=3000
                )
                print(status, "to DOM (ms)", round(1000 * (time.monotonic() - start)))
            assert "print(missing)" not in c.get("/api/state").text
            page.get_by_text("Review shared report").click()
            expect(page.get_by_text("print(missing)", exact=True)).to_be_visible()
            page.locator(".overlay button").first.click()
            page.locator("aside").get_by_text("Practicals", exact=True).click()
            page.locator(".context-nav").get_by_text(
                "Coding Errors", exact=True
            ).click()
            page.get_by_text("Review software", exact=True).click()
            page.get_by_label("Windows application").select_option("Git")
            expect(page.get_by_text("Update on 1 eligible")).to_be_visible()
            page.locator("aside").get_by_text("Computers", exact=True).click()
            expect(page.locator(".run-summary")).to_have_count(1)
            c.post(
                "/api/lab-run",
                headers=h,
                json={"name": "", "source": "Student", "status": "Clear"},
            ).raise_for_status()
            expect(page.locator(".run-summary")).to_have_count(0)
            assert c.get("/api/lab-run", params={"pc": pc["id"]}).status_code == 404
            b.close()
            print(
                "Windows download, run reports, install/update/uninstall requests and declined results passed"
            )
    finally:
        server.terminate()
        server.wait()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        run(Path(folder))
