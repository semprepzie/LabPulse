import asyncio
import os
import secrets
import time
from typing import Annotated

import bcrypt
from fastapi import (
    Depends,
    FastAPI,
    Header,
    Request,
    Response,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func, select
from sqlalchemy.orm.attributes import flag_modified

from catalog import NEEDS, PACKAGES, TITLES, TOOL_LABELS, TOOLS, WINDOWS_APPS, digest
from simulator.virtual_lab import FAULTS, SCENARIOS, log, seat, tick

from .actions import append_message, find, perform, queue, require, summary
from .analytics import concepts, record_run
from .download import (
    browser_extension,
    editor_extension,
    student_bundle,
    student_launcher,
)
from .engine import allocate, analyse, diagnose
from .schemas import Action, Beat, LabRun, Login, Mode, Pair, Result, Student
from .storage import Archive, Device, File, Job, Lab, home, jobs, tx

hosted = os.getenv("LAB_HOSTED") == "1" or os.getenv("RENDER") == "true"
app = FastAPI(
    title="LabPulse", version="1.0", openapi_url=None if hosted else "/openapi.json"
)
password = home / "password.hash"
if hosted:
    secret = os.environ.pop("LAB_PASSWORD", "")
    if not 16 <= len(secret.strip().encode()) <= 72 or len(secret.encode()) > 72:
        raise RuntimeError(
            "Set LAB_PASSWORD to a strong secret of 16–72 bytes in Render."
        )
    hosted_hash = bcrypt.hashpw(secret.encode(), bcrypt.gensalt())
    del secret
elif not password.exists():
    secret = os.getenv("LAB_PASSWORD") or secrets.token_urlsafe(12)
    if not os.getenv("LAB_PASSWORD"):
        print("First login password (save now):", secret, flush=True)
    password.write_bytes(bcrypt.hashpw(secret.encode(), bcrypt.gensalt()))
    del secret
sessions = {}
codes = {}
attempts = {}


def authenticated(cookies):
    return sessions.get(cookies.get("faculty"), 0) > time.time()


def faculty(request: Request):
    require(authenticated(request.cookies), "Sign in required", 401)
    if request.method == "POST":
        require(
            request.headers.get("x-labpulse") == "faculty",
            "Missing request header",
            403,
        )


admin = [Depends(faculty)]


# Single-worker service. Sockets only signal changes. All payloads use authenticated REST.
viewers: set[asyncio.Event] = set()
listeners: dict[asyncio.Event, str] = {}
reviews: dict[str, dict] = {}
# Keep transient editor and browser activity out of the database and exports.
activity: dict[str, tuple[float, dict]] = {}


@app.middleware("http")
async def protect(request: Request, call_next):
    if (
        hosted
        and request.method == "POST"
        and (
            not request.headers.get("content-length", "").isdigit()
            or int(request.headers["content-length"]) > 750000
        )
    ):
        return Response(status_code=413)
    response = await call_next(request)
    if request.method == "POST" and response.status_code == 200:
        for wake in viewers:
            wake.set()
        if request.url.path == "/api/action":
            targets = getattr(request.state, "targets", None)
            for wake, pc in listeners.items():
                if targets is not None and (not targets or pc in targets):
                    wake.set()
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    return response


@app.get("/healthz")
def health():
    with tx() as db:
        ready = db.get(Lab, "real") is not None and os.path.isfile(
            "frontend/dist/index.html"
        )
    return Response(
        "ok" if ready else "unavailable",
        status_code=200 if ready else 503,
        headers={
            "X-LabPulse-Revision": os.getenv("RENDER_GIT_COMMIT", "local")[:12],
            "Cache-Control": "no-store",
        },
    )


@app.get("/join/")
@app.get("/join")
def join():
    from fastapi.responses import FileResponse

    return FileResponse(
        "frontend/dist/join.html", headers={"Cache-Control": "no-store"}
    )


@app.api_route("/LabPulse-Student.exe", methods=["GET", "HEAD"])
def windows_client():
    from fastapi.responses import FileResponse

    name = "LabPulse-Student.exe"
    require(os.path.isfile(name), "Windows build unavailable", 404)
    return FileResponse(
        name,
        media_type="application/octet-stream",
        filename=name,
        headers={"Cache-Control": "no-store"},
    )


@app.get("/LabPulse-Browser.zip")
def browser_download():
    return Response(
        browser_extension(),
        media_type="application/zip",
        headers={
            "Content-Disposition": 'attachment; filename="LabPulse-Browser.zip"',
            "Cache-Control": "no-store",
        },
    )


@app.get("/LabPulse.vsix")
def editor_download():
    return Response(
        editor_extension(),
        media_type="application/octet-stream",
        headers={
            "Content-Disposition": 'attachment; filename="LabPulse.vsix"',
            "Cache-Control": "no-store",
        },
    )


@app.get("/LabPulse-Student.pyz")
def launcher(request: Request):
    server = str(request.base_url).rstrip("/")
    if request.url.hostname == "labpulse.varmalabs.tech":
        server = "https://labpulse.varmalabs.tech"
    elif hosted:
        server = (
            os.getenv("RENDER_EXTERNAL_URL")
            or str(request.base_url.replace(scheme="https"))
        ).rstrip("/")
    return Response(
        student_launcher(server),
        media_type="application/octet-stream",
        headers={
            "Content-Disposition": 'attachment; filename="LabPulse-Student.pyz"',
            "Cache-Control": "no-store",
        },
    )


@app.get("/student.zip")
def download():
    return Response(
        student_bundle(),
        media_type="application/zip",
        headers={
            "Content-Disposition": 'attachment; filename="LabPulse-Student.zip"',
            "Cache-Control": "no-store",
        },
    )


@app.get("/api/session")
def session_status(request: Request):
    return {"authenticated": authenticated(request.cookies)}


@app.post("/api/login")
def login(data: Login, response: Response, request: Request):
    ip = request.client.host
    recent = [x for x in attempts.get(ip, []) if time.time() - x < 60]
    require(len(recent) < 8, "Try again in a minute", 429)
    attempts[ip] = [*recent, time.time()]
    require(
        len(data.password.encode()) <= 72
        and bcrypt.checkpw(
            data.password.encode(), hosted_hash if hosted else password.read_bytes()
        ),
        "Incorrect password",
        401,
    )
    token = secrets.token_urlsafe(32)
    sessions[token] = time.time() + 43200
    response.set_cookie(
        "faculty", token, secure=hosted, httponly=True, samesite="strict", max_age=43200
    )
    attempts.pop(ip, None)
    return {"ok": True}


@app.post("/api/logout", dependencies=admin)
def logout(request: Request, response: Response):
    sessions.pop(request.cookies.get("faculty"), None)
    response.delete_cookie("faculty")


@app.post("/api/pairing", dependencies=admin)
def pairing():
    code = secrets.token_hex(8).upper()
    codes[code] = time.time() + 300
    return {"code": code}


@app.post("/api/register")
def register(data: Pair):
    with tx() as db:
        require(
            codes.pop(data.code.upper(), 0) > time.time(),
            "Invalid or expired code",
            403,
        )
        previous = db.scalar(
            select(Device).where(Device.installation == data.installation)
        )
        obj = db.get(Lab, "real")
        if previous:
            require(
                not any(d["id"] == previous.id for d in obj.data["seats"]),
                "Installation already registered",
                409,
            )
            previous.installation = secrets.token_hex(20)
        token = secrets.token_urlsafe(32)
        pc = f"PC-{db.scalar(select(func.count()).select_from(Device)) + 1:02}"
        db.add(
            Device(id=pc, installation=data.installation, token=digest(token.encode()))
        )
        obj.data["seats"].append(dict(**seat(pc), disabled=True))
        log(obj.data, "Approval requested", pc)
        flag_modified(obj, "data")
        return {"id": pc, "token": token}


def device(db, auth):
    dev = db.scalar(
        select(Device).where(
            Device.token == digest(auth.removeprefix("Bearer ").encode())
        )
    )
    require(dev, "Invalid or revoked token", 401)
    require(dev.approved, "Waiting for faculty approval", 403)
    lab = db.get(Lab, "real")
    flag_modified(lab, "data")
    return dev, lab, find(lab.data, dev.id)


Auth = Annotated[str, Header()]


@app.post("/api/heartbeat")
def heartbeat(data: Beat, authorization: Auth):
    with tx() as db:
        dev, obj, d = device(db, authorization)
        lab = obj.data
        require(data.seq > dev.sequence, "Stale heartbeat", 409)
        dev.sequence = data.seq
        now = time.time()
        if now - d["seen"] >= 15:
            d["checks"].clear()
            log(lab, "Connected", dev.id)
        if d["caps"] != data.caps:
            d["previous"] = d["checks"].get(lab["practical"]) or d.get("previous")
            d["checks"].clear()
        d.update(
            seen=now,
            caps=data.caps,
            metrics=data.metrics.model_dump(),
            autoSetup=data.auto_setup and data.caps.get("Client") == "Windows",
            environment=data.environment,
            apps=None if data.apps is None else [app.model_dump() for app in data.apps],
            allows_install=data.allows_install,
            scanned=data.scanned,
            busy=data.busy,
        )
        if data.editor is None and data.browser is None:
            activity.pop(dev.id, None)
        else:
            activity[dev.id] = (
                now,
                {
                    "editor": None
                    if data.editor is None
                    else [tab.model_dump() for tab in data.editor],
                    "browser": data.browser,
                },
            )
        d["history"] = (d["history"] + [d["metrics"]])[-20:]
        task = None
        for j in jobs(db, dev.id):
            if j.expires < now:
                j.state = "Expired"
                continue
            if j.kind == "restore":
                src = next(
                    (s for s in lab["seats"] if s["id"] == j.payload["source"]), None
                )
                if (
                    not src
                    or src["alias"] != j.payload["alias"]
                    or d["alias"]
                    or src.get("checkpoint", {}).get("hash") != j.payload["hash"]
                ):
                    j.state = "Superseded"
                    continue
            j.state = "Running"
            task = {
                "id": j.id,
                "kind": j.kind,
                "practical": j.practical,
                "payload": j.payload,
                "expires": j.expires,
            }
            break
        return {
            "task": task,
            "practical": lab["practical"],
            "alias": d["alias"],
            "session": lab["start"],
            "sharing": d.get("preview", {}).get("until", 0),
            "help": d["help"],
            "reply": d.get("reply", ""),
            "messages": d.get("messages", []),
            "notice": lab.get("notice", ""),
            "submission": d.get("submission", {}).get("state", ""),
        }


@app.post("/api/result")
def result(data: Result, authorization: Auth):
    with tx() as db:
        dev, obj, d = device(db, authorization)
        lab = obj.data
        job = db.get(Job, data.id)
        require(
            job
            and job.pc == dev.id
            and job.state == "Running"
            and job.expires >= time.time()
            and job.practical == lab["practical"],
            "Stale job",
            409,
        )
        p = job.practical
        if job.kind == "check":
            require(
                [s.name for s in data.stages]
                == [
                    *NEEDS[p],
                    "Disk space",
                    "Execution",
                    "Output file",
                    "Verification",
                ],
                "Incomplete stages",
            )
            require(
                data.ok == all(s.state == "PASS" for s in data.stages),
                "Inconsistent check result",
            )
            if data.ok and any(
                t["state"] == "FAIL"
                for t in (d.pop("previous", None) or d["checks"].get(p, {})).get(
                    "stages", []
                )
            ):
                log(lab, "Reference restored", dev.id, p)
            d["checks"][p] = {
                "stages": [s.model_dump() for s in data.stages],
                "ms": data.ms,
                "time": time.time(),
            }
        if job.kind in ("deliver", "bundle"):
            if job.kind == "bundle":
                job.payload = {"count": len(job.payload.get("files", []))}
            d["delivery"] = data.detail
        if job.kind == "restore" and data.ok:
            require(
                not d["alias"]
                and any(
                    s["id"] == job.payload["source"]
                    and s["alias"] == job.payload["alias"]
                    for s in lab["seats"]
                ),
                "Reassignment changed",
                409,
            )
            d["alias"] = job.payload["alias"]
            d["restored"] = job.payload["hash"]
            for src in lab["seats"]:
                if src["id"] == job.payload["source"]:
                    src["alias"] = ""
        if job.kind in ("install", "reinstall", "deliver"):
            d["previous"] = d["checks"].get(p) or d.get("previous")
            d["checks"].clear()
            queue(db, d, "check", p, {})
        job.state = "Passed" if data.ok else "Failed"
        job.result = data.detail
        log(lab, job.kind + " • " + job.state, dev.id, data.detail[:240])
        flag_modified(obj, "data")
        return {"ok": True}


@app.post("/api/student")
def student(data: Student, authorization: Auth):
    with tx() as db:
        dev, obj, d = device(db, authorization)
        lab = obj.data
        p = lab["practical"]
        now = time.time()
        require(
            data.session == lab["start"],
            "Session changed. Wait for the agent to reconnect.",
            409,
        )
        require(p == data.practical, "Practical changed", 409)
        kind = data.kind
        text = data.text
        detail = ""
        if kind == "help":
            append_message(d, "Student", text)
            d.update(question=text.strip(), asked=now, help="Requested", reply="")
        elif kind == "run":
            require(data.run)
            d["attempts"] = (
                (d["attempts"] + 1 if data.run.error == d["run"].get("error") else 1)
                if data.run.error
                else 0
            )
            d["run"] = dict(**data.run.model_dump(), time=now)
            detail = data.run.error or "Output passed"
        elif kind == "share":
            d["preview"] = {"code": text, "until": now + 60}
        elif kind == "stop":
            d.pop("preview", None)
        else:
            require(text.strip(), "Empty workspace")
            item = {
                "code": text,
                "hash": digest(text.encode()),
                "practical": p,
                "time": now,
                "alias": d["alias"] or dev.id,
            }
            if not d["alias"]:
                d["alias"] = dev.id
            if kind == "submit":
                r = d["run"]
                require(
                    r.get("hash") == item["hash"], "Run this version before submitting"
                )
                require(
                    d.get("submission", {}).get("hash") != item["hash"],
                    "Already submitted",
                    409,
                )
                try:
                    correct = abs(float(r["output"]) - 50) <= 1e-6
                except ValueError:
                    correct = False
                item["state"] = (
                    "Submitted" if not r["error"] and correct else "Validation failed"
                )
                d["submission"] = item
                detail = item["state"]
            else:
                d["checkpoint"] = item
            db.add(File(pc=dev.id, kind=kind, practical=p, data=item))
        log(lab, "student request" if kind == "help" else kind, dev.id, detail)
        if kind == "run":
            record_run(lab, d, diagnose(d, p, now))
        if kind == "submit":
            d["submission"]["version"] = db.scalar(
                select(func.count())
                .select_from(File)
                .where(File.pc == dev.id, File.kind == "submit", File.practical == p)
            )
        return {"message": detail or "Saved"}


@app.post("/api/action", dependencies=admin)
def action(a: Action, request: Request):
    if a.mode == "real":
        request.state.targets = a.ids
    with tx() as db:
        obj = db.get(Lab, a.mode)
        obj.data = perform(db, obj.data, a)
        flag_modified(obj, "data")
    if a.mode == "real" and a.action in {"remove", "select", "new_session"}:
        for pc in a.ids if a.action == "remove" else list(activity):
            activity.pop(pc, None)
        for pc in a.ids if a.action == "remove" else list(reviews):
            reviews.pop(pc, None)
    return {"ok": True}


@app.get("/api/state", dependencies=admin)
def state(mode: Mode = "real"):
    with tx() as db:
        obj = db.get(Lab, mode)
        lab = obj.data
        now = time.time()
        if mode == "sim":
            if now - lab.get("last", 0) >= 2:
                tick(lab, now)
                lab["last"] = now
                flag_modified(obj, "data")
            else:
                for s in lab["seats"]:
                    if "offline" not in s["faults"]:
                        s["seen"] = now
        for pc, (seen, _) in list(activity.items()):
            if now - seen >= 15:
                activity.pop(pc, None)
        data = {**lab, **analyse(lab, now)}
        for d in data["seats"]:
            if d.get("preview", {}).get("until", 0) < now or not d["online"]:
                d.pop("preview", None)
            report = reviews.get(d["id"]) if mode == "real" else None
            if report and d["online"] and report["until"] > now:
                d["labRun"] = {
                    k: report[k]
                    for k in (
                        "source",
                        "name",
                        "status",
                        "time",
                        "until",
                        "shared",
                        "category",
                    )
                }
            if mode == "real" and d["online"] and not d.get("disabled"):
                seen, snapshot = activity.get(d["id"], (0, {}))
                if now - seen < 15:
                    d.update(snapshot)
            if not d["online"]:
                d["autoSetup"] = False
                d["apps"] = None
                d["environment"] = None
            if "checkpoint" in d:
                d["checkpoint"] = {
                    k: v for k, v in d["checkpoint"].items() if k != "code"
                }
        data["allocation"] = allocate(
            data["seats"], lab["requests"], lab["reserved"], now
        )
        data["jobs"] = []
        data["concepts"] = concepts(lab["events"])
        if mode == "real":
            for j in db.scalars(select(Job).order_by(Job.created.desc()).limit(100)):
                if j.state in ("Queued", "Running") and j.expires < now:
                    j.state = "Expired"
                data["jobs"].append(
                    {
                        "id": j.id,
                        "pc": j.pc,
                        "kind": j.kind,
                        "package": j.payload.get("package", ""),
                        "state": j.state,
                        "result": j.result,
                        "time": j.created,
                        "practical": j.practical,
                    }
                )
        data.update(
            mode=mode,
            now=now,
            titles=TITLES,
            needs=NEEDS,
            packages=PACKAGES,
            tools=TOOLS,
            windowsApps=WINDOWS_APPS,
            lanProfiles=getattr(app.state, "lan_profiles", []),
            toolLabels=TOOL_LABELS,
            scenarios=SCENARIOS,
            faultOptions=FAULTS,
            archives=[
                {"id": i, "created": t}
                for i, t in db.execute(
                    select(Archive.id, Archive.created)
                    .where(Archive.mode == mode)
                    .order_by(Archive.id.desc())
                )
            ],
        )
        return data


@app.get("/api/submissions", dependencies=admin)
def submissions(pc: str, practical: str):
    with tx() as db:
        rows = db.scalars(
            select(File)
            .where(File.pc == pc, File.practical == practical, File.kind == "submit")
            .order_by(File.created.desc())
        )
        return [dict(id=r.id, created=r.created, **r.data) for r in rows]


@app.get("/api/report", dependencies=admin)
def report(mode: Mode, id: int | None = None):
    with tx() as db:
        if id:
            entry = db.get(Archive, id)
            require(entry and entry.mode == mode, "Unknown archive", 404)
            return entry.report
        return summary(db.get(Lab, mode).data)


@app.post("/api/lab-run")
async def lab_run(data: LabRun, authorization: Auth):
    with tx() as db:
        dev, _obj, d = device(db, authorization)
        pc = dev.id
        require(time.time() - d["seen"] < 15, "Reconnect the student app", 409)
    if data.status == "Clear":
        reviews.pop(pc, None)
    else:
        now = time.time()
        report = {
            **data.model_dump(),
            "shared": bool(data.code or data.error),
            "time": now,
            "until": now + 600,
        }
        reviews[pc] = report

        def expire():
            if reviews.get(pc, {}).get("time") == now:
                reviews.pop(pc, None)

        asyncio.get_running_loop().call_later(600, expire)
    return {"ok": True}


@app.get("/api/lab-run", dependencies=admin)
def review_run(pc: str):
    with tx() as db:
        d = find(db.get(Lab, "real").data, pc)
        report = reviews.get(pc)
        require(
            report
            and not d.get("disabled")
            and time.time() - d["seen"] < 15
            and report["until"] > time.time(),
            "Report expired",
            404,
        )
        return report


@app.websocket("/device-live")
async def device_live(ws: WebSocket):
    auth = ws.headers.get("authorization", "")
    if not auth.startswith("Bearer "):
        await ws.close(code=1008)
        return
    with tx() as db:
        dev = db.scalar(select(Device).where(Device.token == digest(auth[7:].encode())))
        pc = dev.id if dev and dev.approved else None
    if not pc:
        await ws.close(code=1008)
        return
    await ws.accept()
    wake = asyncio.Event()
    listeners[wake] = pc
    disconnect = asyncio.create_task(ws.receive())
    try:
        while True:
            event = asyncio.create_task(wake.wait())
            try:
                await asyncio.wait(
                    {disconnect, event}, timeout=12, return_when=asyncio.FIRST_COMPLETED
                )
            finally:
                event.cancel()
            if disconnect.done():
                break
            if not wake.is_set():
                with tx() as db:
                    current = db.get(Device, pc)
                    if (
                        not current
                        or not current.approved
                        or current.token != digest(auth[7:].encode())
                    ):
                        break
            await ws.send_text("wake" if wake.is_set() else "ping")
            wake.clear()
    except (OSError, RuntimeError, WebSocketDisconnect):
        pass
    finally:
        disconnect.cancel()
        listeners.pop(wake, None)


@app.websocket("/live")
async def live(ws: WebSocket):
    if not authenticated(ws.cookies) or ws.headers.get("origin", "").split("://")[
        -1
    ] != ws.headers.get("host"):
        await ws.close(code=1008)
        return
    await ws.accept()
    wake = asyncio.Event()
    viewers.add(wake)
    try:
        while authenticated(ws.cookies):
            wake.clear()
            await ws.send_json({"refresh": time.time()})
            try:
                await asyncio.wait_for(wake.wait(), timeout=2)
                await asyncio.sleep(0.12)
            except TimeoutError:
                pass
    except (OSError, RuntimeError, WebSocketDisconnect):
        pass
    finally:
        viewers.discard(wake)


if os.path.isdir("frontend/dist"):
    app.mount("/", StaticFiles(directory="frontend/dist", html=True))
