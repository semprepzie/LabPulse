"""Run from the project root after building, with Playwright and Chromium installed."""

import os
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx
from playwright.sync_api import expect, sync_playwright


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def wait(fn):
    for _ in range(90):
        try:
            if fn():
                return
        except httpx.TransportError:
            pass
        time.sleep(0.5)
    raise AssertionError("Operation timed out: " + str(fn))


def test(folder, children):
    password = secrets.token_urlsafe(20)
    port = free_port()
    base = f"http://127.0.0.1:{port}"
    python = os.getenv("APP_PYTHON", sys.executable)

    def start(*args):
        proc = subprocess.Popen(
            [python, *args],
            env={
                **os.environ,
                "LAB_POSTGRES_URL": "",
                "LAB_PASSWORD": password,
                "LAB_HOME": str(folder),
            },
        )
        children.append(proc)

    start("server.py", "--port", str(port))
    c = httpx.Client(base_url=base, headers={"X-LabPulse": "faculty"})
    wait(lambda: c.get("/api/session").is_success)
    c.post("/api/login", json={"password": password}).raise_for_status()

    def state():
        return c.get("/api/state").raise_for_status().json()

    def act(op, **kw):
        c.post(
            "/api/action", json=dict(action=op, mode="real", **kw)
        ).raise_for_status()

    ports = []
    for i in range(3):
        code = c.post("/api/pairing").json()["code"]
        student = free_port()
        ports.append(student)
        start(
            "-m",
            "agent.main",
            "--port",
            str(student),
            "--root",
            str(folder / str(i)),
            "--server",
            base,
            "--code",
            code,
            *(["--no-browser"] if i == 0 else ["--allow-install"] if i == 1 else []),
        )
        wait(lambda i=i: len(state()["seats"]) == i + 1)
        act("approve", ids=[state()["seats"][i]["id"]])
    wait(lambda: all(s["online"] for s in state()["seats"]))
    act("check")
    wait(lambda: state()["passed"] == 3)
    print("Three independent agents passed Basic Python", flush=True)
    with sync_playwright() as pl:
        b = pl.chromium.launch(executable_path=shutil.which("chromium"))
        p = b.new_page(viewport={"width": 1366, "height": 768})
        p.set_default_timeout(4500)
        errors = []

        def watch(t):
            t.on("pageerror", lambda e: errors.append(str(e)))
            t.on(
                "console",
                lambda m: errors.append(m.text) if m.type == "error" else None,
            )
            t.on("dialog", lambda d: d.accept())

        watch(p)
        p.add_init_script("""window.opens=0;window.WebSocket=class extends WebSocket {
        constructor(...args){super(...args); window.activeSocket=this;this.onopenCounter=()=>window.opens++;this.addEventListener('open',this.onopenCounter)}
        }""")
        p.goto(base)
        p.fill("input", password)
        p.locator("button").first.click()
        p.wait_for_selector(".pc")
        p.wait_for_timeout(500)
        expect(p.get_by_text("Live updates", exact=False).first).to_be_visible()
        p.evaluate("activeSocket.close()")
        p.wait_for_function("window.opens >= 2", timeout=8000)
        p.wait_for_selector("text=Live updates", timeout=8000)

        def click(t, name):
            t.get_by_text(name, exact=True).first.click()

        groups = p.locator("aside a")
        assert groups.count() == 7
        destinations = {
            name: i
            for i, group in enumerate(groups.all())
            for name in group.get_attribute("data-pages").split("|")
        }

        def side(name):
            group = groups.nth(destinations[name])
            group.click()
            if group.get_attribute("data-pages").split("|")[0] != name:
                p.locator(".context-nav").get_by_text(name, exact=True).click()

        names = list(destinations)
        assert len(names) == 31
        for n in names:
            side(n)
            expect(p.locator("h1").first).to_have_text(n)
            p.wait_for_timeout(80)
            assert not p.evaluate("document.documentElement.scrollWidth>innerWidth"), n
        print(len(names), "pages", errors, flush=True)
        for n in names:
            if n == "All Tools":
                continue
            side("All Tools")
            p.locator(".tools").get_by_text(n, exact=True).click()
            expect(p.locator("h1").first).to_have_text(n)
        print("tool links passed", flush=True)
        p.set_viewport_size({"width": 1920, "height": 1080})
        side("Expo Demo")
        p.locator(".tools button").first.click()
        p.wait_for_selector(".pc")
        assert not p.evaluate("document.documentElement.scrollWidth>innerWidth")
        side("Common Incidents")
        click(p, "Repair & revalidate")
        p.wait_for_selector("text=No active blockers", timeout=3000)
        side("Coding Errors")
        p.wait_for_selector("text=Probable programming error")
        side("Session Reports")
        with p.expect_download() as dl:
            click(p, "CSV")
        print("download", dl.value.suggested_filename)
        click(p, "Real")
        side("Faculty Dashboard")
        p.wait_for_selector(".pc")
        side("Computer Monitoring")
        p.get_by_text("Manage software").first.click()
        drawer = p.locator(".drawer")
        expect(drawer.get_by_text("Sharing off")).to_be_visible()
        drawer.get_by_text("Show all", exact=False).click()
        expect(drawer.get_by_text("Git", exact=True)).to_be_visible()
        click(drawer, "Rescan")
        wait(
            lambda: any(
                j["kind"] == "scan" and j["state"] == "Passed" for j in state()["jobs"]
            )
        )
        drawer.locator("button").first.click()
        side("File Distribution")
        click(p, "Select all")
        folder = folder.resolve()
        docs = folder / "Lesson 1"
        docs.mkdir(exist_ok=True)
        (docs / "guide.txt").write_text("read me")
        p.get_by_label("Folder", exact=True).set_input_files(str(docs))
        click(p, "Send to eligible laptops")
        wait(
            lambda: (
                len(
                    [
                        j
                        for j in state()["jobs"]
                        if j["kind"] == "bundle" and j["state"] == "Passed"
                    ]
                )
                == 3
            )
        )
        assert len(list(folder.rglob("delivery-*/Lesson 1/guide.txt"))) == 3
        print("Folder received on three devices", flush=True)
        side("Software Distribution")
        click(p, "PC-03")
        expect(p.get_by_text("Install / update")).to_be_disabled()
        click(p, "Clear")
        click(p, "PC-02")
        expect(p.get_by_text("Install / update")).to_be_enabled()
        if os.getenv("CHECK_DOWNLOADS"):
            p.get_by_label("Managed software").select_option("node")
            click(p, "Install / update")
            wait(lambda: state()["seats"][1]["caps"].get("node"))
            wait(lambda: state()["passed"] == 3)
            click(p, "Reapply")
            wait(
                lambda: any(
                    j["kind"] == "reinstall" and j["state"] == "Passed"
                    for j in state()["jobs"]
                )
            )
            wait(lambda: state()["passed"] == 3)
            print("Node bundle installed, reapplied and revalidated", flush=True)
        print("Desktop agent monitoring and controls passed", flush=True)
        s = b.new_page()
        watch(s)
        s.set_default_timeout(5000)
        s.goto(f"http://127.0.0.1:{ports[0]}/student.html")
        editor = s.locator(".cm-content")

        def run(code):
            editor.click()
            s.keyboard.press("Control+a")
            s.keyboard.insert_text(code)
            click(s, "Run")

        run("print(12 + )")
        s.wait_for_selector("text=SyntaxError")
        side("Coding Errors")
        p.wait_for_selector("text=Probable programming error")
        run("print(49)")
        s.wait_for_selector("text=Incorrect output")
        run("print(50)")
        s.wait_for_selector("text=Passed · 1/1")
        click(s, "Save checkpoint")
        s.wait_for_selector("text=Saved")
        click(s, "Share editor snapshot for 60s")
        side("Workspace Preview")
        p.wait_for_selector("pre")
        s.get_by_text("Stop sharing").click()
        p.wait_for_selector("pre", state="detached")
        click(s, "Submit practical")
        side("Submission Management")
        click(p, "Confirm reviewed")
        p.wait_for_selector("text=Verified")
        click(p, "Hybrid")
        side("Faculty Dashboard")
        expect(p.locator(".pc")).to_have_count(13)
        expect(p.locator(".stats button").nth(2).locator("b")).to_have_text("3")
        click(p.locator(".switch"), "Simulation")
        side("Virtual Laboratory")
        click(p, "Pause metrics")
        click(p, "Resume metrics")
        p.locator("article select").first.select_option("60")
        click(p, "Start / reset")
        expect(p.locator(".pc")).to_have_count(60)
        side("Fault Injection")
        click(p, "Select all")
        p.locator("article select").first.select_option("Low disk")
        click(p, "Apply input")
        expect(p.locator(".badge.INSUFFICIENT")).to_be_visible()
        assert not errors, errors
        print("Student, hybrid isolation and fault injection passed", flush=True)
        b.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        children = []
        try:
            test(Path(folder), children)
        finally:
            for child in children:
                child.terminate()
                child.wait(timeout=10)
