"""Visible student client. Run from the repository root with python -m agent.main."""

import argparse
import json
import secrets
import subprocess
import threading
import time
import webbrowser
from pathlib import Path

import httpx
import psutil
import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from catalog import STARTER, TITLES, TOOLS

from .files import deliver, deliver_folder
from .monitor import Usage, inventory, running_apps
from .practical import (
    capabilities,
    exercise,
    initialise,
    install,
    python_path,
    reference,
)
from .toolchains import provision


def metrics(root):
    ram = psutil.virtual_memory()
    disk = psutil.disk_usage(str(root))
    return {
        "cpu": psutil.cpu_percent(),
        "ram": ram.percent,
        "available": round(ram.available / 1e9, 2),
        "free": round(disk.free / 1e9, 2),
        "disk": disk.percent,
        "uptime": int(time.time() - psutil.boot_time()),
    }


def save(path, obj):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj))
    tmp.chmod(0o600)
    tmp.replace(path)


def execute(root, task, allow_install):
    p = task["practical"]
    data = task["payload"]
    if task["expires"] < time.time():
        raise ValueError("Task expired")
    if task["kind"] == "check":
        report = reference(root, p)
        ok = all(s["state"] == "PASS" for s in report["stages"])
        return dict(
            **report, ok=ok, detail="Verified 50" if ok else "Inspect failed stages"
        )
    if task["kind"] == "bundle":
        detail = deliver_folder(root, data["files"])
    elif task["kind"] == "deliver":
        detail = deliver(root, data)
    elif task["kind"] == "restore":
        detail = deliver(root, data, True)
    elif task["kind"] in ("install", "reinstall") and allow_install:
        name = data["package"]
        if name in TOOLS:
            detail = provision(root, python_path(root), name)
        else:
            detail = install(root, name, reinstall=task["kind"] == "reinstall")
    elif task["kind"] == "scan":
        detail = "Tool inventory refreshed"
    else:
        raise ValueError(
            "Task not authorised locally. Enable --allow-install for approved packages."
        )
    return {"ok": True, "detail": detail}


class Client:
    def __init__(self, root, config, allow_install):
        self.root = root
        self.config = config
        self.allow = allow_install
        self.http = httpx.Client(
            base_url=config["server"],
            headers={"Authorization": "Bearer " + config["token"]},
            timeout=8,
            trust_env=False,
        )
        self.info = {
            "id": config["id"],
            "online": False,
            "message": "Connecting",
            "titles": TITLES,
            "starter": STARTER,
        }
        self.pending = None
        self.running = None
        self.caps = capabilities(root)
        self.share_apps = False
        self.apps = []
        self.last_task = ""
        self.busy = ""
        self.scanned = 0
        self.usage = Usage()
        self.scan_lock = threading.Lock()
        self.ledger = root / "tasks.json"
        self.results = (
            json.loads(self.ledger.read_text()) if self.ledger.exists() else {}
        )
        self.choice = None

    def refresh(self):
        with self.scan_lock:
            self.caps = inventory(self.root)
            self.scanned = time.time()

    def post(self, path, body):
        r = self.http.post("/api/" + path, json=body)
        if not r.is_success:
            raise ValueError(str(r.json()["detail"])[:300])
        return r.json()

    def work(self, task):
        key = task["id"]
        self.results[key] = {
            "ok": False,
            "detail": "Interrupted before confirmation; retry manually",
        }
        save(self.ledger, self.results)
        try:
            self.busy = (
                task["kind"] + " " + task["payload"].get("package", task["practical"])
            )
            print("Faculty task:", self.busy, flush=True)
            if task["kind"] == "restore" and self.choice != (key, "accept"):
                raise ValueError("Student declined restore")
            result = execute(self.root, task, self.allow)
            if task["kind"] == "restore":
                self.info["recovered"] = task["payload"]["code"]
            if task["kind"] in ("install", "reinstall", "scan", "deliver"):
                self.refresh()
        except (
            ValueError,
            KeyError,
            OSError,
            RuntimeError,
            TypeError,
            httpx.HTTPError,
            subprocess.SubprocessError,
        ) as e:
            result = {"ok": False, "detail": str(e)[-1200:]}
        self.last_task = self.busy + (
            " completed" if result["ok"] else " failed: " + result["detail"][:150]
        )
        self.busy = ""
        print(self.last_task, flush=True)
        self.results[key] = result
        save(self.ledger, self.results)
        self.running = None
        self.choice = None
        self.pending = None

    def loop(self):
        next_scan = 0
        while True:
            try:
                self.config["seq"] = max(self.config["seq"] + 1, time.time_ns())
                save(self.root / "config.json", self.config)
                if (
                    time.monotonic() >= next_scan
                    and not self.running
                    and not self.scan_lock.locked()
                ):
                    next_scan = time.monotonic() + 300
                    threading.Thread(target=self.refresh, daemon=True).start()
                self.apps = running_apps() if self.share_apps else []
                reply = self.post(
                    "heartbeat",
                    {
                        "seq": self.config["seq"],
                        "caps": self.caps,
                        "metrics": {**metrics(self.root), **self.usage.sample()},
                        "apps": self.apps if self.share_apps else None,
                        "allows_install": self.allow,
                        "busy": self.busy,
                        "scanned": self.scanned,
                    },
                )
                task = reply.pop("task")
                if not self.info["online"]:
                    print("Connected as", self.info["id"], flush=True)
                if reply["practical"] != self.info.get("practical") or reply[
                    "session"
                ] != self.info.get("session"):
                    self.info.pop("recovered", None)
                self.info.update(**reply, online=True, message="Connected")
                # A new inventory invalidates earlier checks. Finish scanning first.
                if task and not self.running and not self.scan_lock.locked():
                    key = task["id"]
                    if key in self.results:
                        self.post("result", dict(id=key, **self.results[key]))
                    elif task["kind"] == "restore" and (
                        not self.choice or self.choice[0] != key
                    ):
                        if not self.pending:
                            print(
                                "Recovery requested. Confirm in the local LabPulse panel or optional editor.",
                                flush=True,
                            )
                        self.pending = task
                    else:
                        self.running = key
                        threading.Thread(
                            target=self.work, args=(task,), daemon=True
                        ).start()
                elif not task:
                    self.pending = None
                    self.choice = None
            except (
                ValueError,
                KeyError,
                OSError,
                RuntimeError,
                TypeError,
                httpx.HTTPError,
                subprocess.SubprocessError,
            ) as e:
                self.pending = None
                self.choice = None
                if self.info["message"] != str(e):
                    print(str(e), flush=True)
                self.info.update(online=False, message=str(e))
            time.sleep(5)


def local_app(client, port):
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1"])

    @app.get("/local")
    def state():
        return dict(
            **client.info,
            restore=client.pending["payload"]["alias"] if client.pending else None,
        )

    @app.post("/local")
    async def request(req: Request):
        if (
            req.headers.get("origin") != f"http://127.0.0.1:{port}"
            or req.headers.get("x-labpulse") != "student"
        ):
            raise HTTPException(403, "Local requests only")
        body = await req.json()
        kind = body.get("kind")
        if kind in ("accept", "decline") and client.pending:
            client.choice = (client.pending["id"], kind)
            return {"message": "Response recorded"}
        data = {
            "kind": kind,
            "session": body.get("session"),
            "practical": body["practical"],
            "text": body.get("text", ""),
        }
        if kind == "run":
            data["run"] = exercise(data["text"])
            data["text"] = ""
        try:
            result = client.post("student", data)
            return {**result, "run": data.get("run")}
        except (ValueError, httpx.HTTPError) as exc:
            raise HTTPException(400, str(exc))

    app.mount("/", StaticFiles(directory="frontend/dist", html=True))
    return app


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.home() / ".labpulse")
    parser.add_argument("--server")
    parser.add_argument("--code")
    parser.add_argument(
        "--pair", action="store_true", help="Pair with a new faculty server"
    )
    parser.add_argument("--port", type=int, default=3100)
    parser.add_argument("--allow-install", action="store_true")
    ui = parser.add_mutually_exclusive_group()
    ui.add_argument(
        "--no-browser",
        action="store_true",
        help="Serve the optional editor without opening a tab (legacy)",
    )
    ui.add_argument(
        "--editor", action="store_true", help="Open the optional student exercise"
    )
    ui.add_argument(
        "--panel", action="store_true", help="Show a local status and consent window"
    )
    parser.add_argument(
        "--share-apps",
        action="store_true",
        help="Share approved lab program names, instance counts and memory use",
    )
    args = parser.parse_args()
    root = args.root.resolve()
    initialise(root)
    path = root / "config.json"
    if path.exists() and not args.pair:
        config = json.loads(path.read_text())
    else:
        address = (
            (
                args.server
                or input(
                    "Faculty URL (https://your-service.onrender.com or http://LAN-IP:3000): "
                )
            )
            .strip()
            .rstrip("/")
        )
        from ipaddress import ip_address
        from urllib.parse import urlsplit

        url = urlsplit(address)
        if (
            not url.hostname
            or url.username
            or url.password
            or url.path
            or url.query
            or url.fragment
        ):
            raise SystemExit(
                "Enter just the faculty URL with no path or login details."
            )
        if url.scheme != "https":
            try:
                private = ip_address(url.hostname).is_private
            except ValueError:
                private = url.hostname == "localhost"
            if url.scheme != "http" or not private:
                raise SystemExit("Use HTTPS for hosted servers.")
        code = args.code or input("One-use pairing code: ").strip()
        uid = root / "installation"
        if not uid.exists():
            uid.write_text(secrets.token_hex(20))
        r = httpx.post(
            address.rstrip("/") + "/api/register",
            json={"code": code, "installation": uid.read_text()},
            timeout=60,
            trust_env=False,
        )
        if not r.is_success:
            raise SystemExit(r.text)
        config = dict(**r.json(), server=address, seq=0)
        save(path, config)
    client = Client(root, config, args.allow_install)
    client.share_apps = args.share_apps
    print(
        "LabPulse active • device health, tool inventory and check results every 5s. Ctrl+C stops. App sharing:",
        client.share_apps,
        "Approved installs:",
        args.allow_install,
        flush=True,
    )
    threading.Thread(target=client.loop, daemon=True).start()
    if args.panel:
        from .panel import panel

        panel(client)
        return
    if not (args.editor or args.no_browser):
        try:
            threading.Event().wait()
            return
        except KeyboardInterrupt:
            return
    url = f"http://127.0.0.1:{args.port}/student.html"
    print(url, flush=True)
    if not args.no_browser:
        threading.Timer(1, lambda: webbrowser.open(url)).start()
    uvicorn.run(
        local_app(client, args.port), host="127.0.0.1", port=args.port, access_log=False
    )


if __name__ == "__main__":
    main()
