import base64
import secrets
import time

from fastapi import HTTPException

from agent.files import unpack_files, valid
from catalog import DATA, PACKAGES, TITLES, TOOLS, WINDOWS_APPS, digest
from simulator.virtual_lab import (
    FAULTS,
    base,
    build,
    inject,
    log,
    repair,
    seat,
    validate,
)

from .analytics import record_run, session_stats
from .engine import allocate, analyse, diagnose
from .storage import Archive, Device, Job, jobs


def require(ok, message="Invalid request", code=400):
    if not ok:
        raise HTTPException(code, message)


def find(lab, pc):
    d = next((d for d in lab["seats"] if d["id"] == pc), None)
    require(d, "Unknown device", 404)
    return d


def queue(db, d, kind, p, payload):
    for j in jobs(db, d["id"]):
        if (
            j.expires > time.time()
            and j.kind == kind
            and j.practical == p
            and j.payload == payload
        ):
            return
    db.add(
        Job(
            id=secrets.token_hex(12),
            pc=d["id"],
            kind=kind,
            practical=p,
            payload=payload,
            expires=time.time() + 600,
        )
    )


def summary(lab):
    now = time.time()
    data = analyse(lab, now)
    return dict(
        stats=session_stats(lab, data),
        name=lab.get("name", "Computer Lab 01"),
        **{k: lab[k] for k in ("practical", "start", "events")},
        end=now,
        **{k: v for k, v in data.items() if k != "seats"},
        seats=[
            {
                k: s.get(k)
                for k in (
                    "id",
                    "alias",
                    "status",
                    "online",
                    "blockers",
                    "cause",
                    "help",
                    "submission",
                    "run",
                    "restored",
                )
            }
            for s in data["seats"]
        ],
    )


def append_message(seat, author, text):
    text = text.strip()
    require(0 < len(text) <= 500 and "\0" not in text, "Use 1–500 characters")
    entry = {"author": author, "text": text, "time": time.time()}
    seat["messages"] = [*seat.get("messages", []), entry][-20:]


def perform(db, lab, a):
    op = a.action
    v = a.value
    p = lab["practical"]
    sim = a.mode == "sim"
    targets = [find(lab, i) for i in dict.fromkeys(a.ids)]
    if op in ("bundle", "app_install", "app_update", "app_remove"):
        require(
            not sim and targets and a.confirmed, "Select real computers and confirm"
        )
        for d in targets:
            require(
                not d.get("disabled") and time.time() - d["seen"] < 15,
                "Select approved online laptops",
            )
        if op == "bundle":
            require(
                all(d["caps"].get("Folders") == "1" for d in targets),
                "Update the student client for folders",
            )
            items = [f.model_dump() for f in a.files]
            try:
                for item, (_, data) in zip(
                    items, unpack_files(items, verify=False), strict=True
                ):
                    item["hash"] = digest(data)
            except ValueError as exc:
                raise HTTPException(400, str(exc)) from exc
            payload = {"files": items}
        else:
            require(v in WINDOWS_APPS, "Unknown Windows application")
            for d in targets:
                caps = d["caps"]
                require(
                    caps.get("Client") == "Windows"
                    and caps.get("WinGet") == "Installed"
                    and not d.get("busy"),
                    "Windows client with WinGet required",
                )
                if a.automatic:
                    require(
                        op in ("app_install", "app_update") and d.get("autoSetup"),
                        "Session approval required for automatic setup",
                    )
                eligible = (
                    caps.get(v) == "Missing"
                    if op == "app_install"
                    else bool(caps.get("update." + v))
                )
                if op == "app_remove":
                    eligible = caps.get("managed." + v) == WINDOWS_APPS[v]
                require(eligible, "Rescan before requesting this change")
            payload = {"package": v}
            if a.automatic:
                payload["automatic"] = True
        for d in targets:
            queue(db, d, op, p, payload)
        log(lab, op, ", ".join(a.ids), v)
        return lab
    if op in (
        "remove",
        "install",
        "reinstall",
        "deliver",
        "restore",
        "reset",
        "repair",
        "rollback",
    ):
        require(a.confirmed, "Confirmation required")
    if op in (
        "approve",
        "remove",
        "install",
        "reinstall",
        "scan",
        "deliver",
        "restore",
        "repair",
        "inject",
        "help",
        "confirm",
        "rollback",
    ):
        require(targets, "Select computers")
    if op in ("inject", "reset", "pause", "resume", "speed", "repair", "rollback"):
        require(sim, "Simulation only")
    if op == "reset":
        require(a.count in (5, 10, 20, 30, 60))
        return build(a.count, a.seed, a.scenario)
    if op == "new_session":
        require(
            not sim and a.confirmed and v.strip(),
            "Confirm a new real session with a name",
        )
        require(
            not any(j.expires > time.time() for j in jobs(db)),
            "Wait for pending jobs to finish or expire",
        )
        db.add(Archive(mode="real", report=summary(lab)))
        new = base()
        new.update(name=v, start=time.time(), practical=p, required=lab["required"])
        for old in lab["seats"]:
            d = seat(old["id"])
            d.update({k: old[k] for k in ("seen", "caps", "metrics", "disabled")})
            new["seats"].append(d)
        log(new, "Session started", detail=v)
        return new
    if op == "select":
        require(v in TITLES)
        if v != p:
            lab["practical"] = v
            lab["reviewed"] = []
            lab["requests"] = {}
            for d in lab["seats"]:
                for k in (
                    "previous",
                    "run",
                    "help",
                    "submission",
                    "preview",
                    "checkpoint",
                    "attempts",
                    "reply",
                    "asked",
                    "question",
                    "messages",
                ):
                    d.pop(k, None)
                d.update(run={}, help="", attempts=0)
                d["checks"].pop(v, None)
            if not sim:
                require(
                    not any(
                        j.state == "Running"
                        and j.kind != "check"
                        and j.expires > time.time()
                        for j in jobs(db)
                    ),
                    "Wait for active operations to finish before switching",
                )
                for j in jobs(db):
                    j.state = "Superseded"
        lab["required"] = a.count
    elif op == "settings":
        lab["threshold"] = a.count
    elif op == "broadcast":
        require(v.strip())
        lab["notice"] = v
    elif op == "archive":
        db.add(Archive(mode=a.mode, report=summary(lab)))
    elif op == "review":
        if v not in lab["reviewed"]:
            lab["reviewed"].append(v)
    elif op in ("pause", "resume"):
        lab["paused"] = op == "pause"
    elif op == "speed":
        require(a.count in (1, 2, 4))
        lab["speed"] = a.count
    elif op == "allocate":
        require(a.requests and all(k.strip() for k in a.requests))
        lab.update(requests=a.requests, reserved=a.ids)
        result = allocate(lab["seats"], a.requests, a.ids, time.time())
        for d in lab["seats"]:
            new_alias = next(
                (k for k, id in result["assignments"].items() if id == d["id"]), ""
            )
            if not sim and (d.get("checkpoint") or d.get("submission")):
                require(
                    new_alias == d["alias"],
                    "Cannot reassign active saved work. Use Workspace Rescue or a new session.",
                )
            d["alias"] = new_alias
    elif op == "restore":
        require(len(targets) == 1)
        src = find(lab, v)
        d = targets[0]
        cp = src.get("checkpoint")
        require(
            src != d
            and cp
            and cp["practical"] == p
            and cp["alias"] == src["alias"]
            and digest(cp["code"].encode()) == cp["hash"],
            "Checkpoint missing or ownership mismatch",
        )
        require(
            diagnose(d, p, time.time())["status"] == "Ready"
            and not d.get("checkpoint")
            and not d.get("submission")
            and d["id"] not in lab["reserved"],
            "Select a verified spare without saved work",
        )
        if sim:
            d.update(checkpoint=cp, alias=cp["alias"], restored=cp["hash"])
            src["alias"] = ""
        else:
            require(not d["alias"], "Use an unassigned spare")
            require(
                not any(
                    j.kind == "restore"
                    and j.expires > time.time()
                    and (j.pc == d["id"] or j.payload["source"] == v)
                    for j in jobs(db)
                ),
                "Restore already pending",
            )
            queue(db, d, "restore", p, dict(**cp, source=v))
    elif op in ("approve", "remove"):
        require(not sim)
        for d in targets:
            dev = db.get(Device, d["id"])
            if op == "approve":
                dev.approved = True
                d["disabled"] = False
            else:
                for j in jobs(db):
                    if j.pc == dev.id:
                        j.state = "Revoked"
                dev.token = secrets.token_hex(32)
                dev.approved = False
                lab["seats"].remove(d)
    else:
        if op == "check" and not targets:
            targets = [s for s in lab["seats"] if not s.get("disabled")]
        payload = {}
        if op in ("scan", "reinstall"):
            require(not sim, "Real devices only")
        if op in ("install", "reinstall"):
            require(v in PACKAGES or (not sim and v in TOOLS), "Unapproved package")
            payload = {"package": v}
        if op == "deliver":
            require(valid(v), "Only simple CSV, JSON, TXT and PDF filenames")
            try:
                raw = base64.b64decode(a.content, validate=True)
            except ValueError:
                raise HTTPException(400, "Invalid base64")
            require(0 < len(raw) <= 512000, "Maximum size 500 KiB")
            payload = {"name": v, "content": a.content, "hash": digest(raw)}
        for d in targets:
            before = diagnose(d, p, time.time())
            if op == "help":
                require(
                    v
                    in (
                        "Acknowledged",
                        "Assigned",
                        "In progress",
                        "Resolved",
                        "Requested",
                    )
                )
                d["help"] = v
                if a.content.strip():
                    append_message(d, "Faculty", a.content)
                    d["reply"] = a.content.strip()
                d.setdefault("asked", time.time())
            elif op == "confirm":
                require(
                    d.get("submission") and d["submission"]["state"] == "Submitted",
                    "No passing submission",
                )
                d["submission"]["state"] = "Verified"
            elif op == "inject":
                require(v in FAULTS)
                inject(d, v, p)
                if v in (
                    "SyntaxError",
                    "ZeroDivisionError",
                    "Incorrect output",
                    "Correct code",
                ):
                    log(lab, "Student exercise", d["id"], v)
                    record_run(lab, d, diagnose(d, p, time.time()))
                if v == "Help request":
                    log(lab, "help request", d["id"])
            elif sim:
                if op == "repair":
                    require(
                        v in diagnose(d, p, time.time())["blockers"], "No such blocker"
                    )
                    repair(d, v)
                elif op == "rollback":
                    d["baselineBackup"] = [d["caps"].copy(), d["faults"].copy()]
                    inject(d, "Recover system", p)
                elif op == "install":
                    repair(d, v)
                elif op == "deliver":
                    d["delivery"] = "Simulated receipt: " + v
                    if v == "marks.csv" and raw == DATA:
                        repair(d, v)
                validate(d, p)
            else:
                require(not d.get("disabled"), "Approval required")
                require(op in ("install", "reinstall", "scan", "deliver", "check"))
                if op in ("install", "reinstall"):
                    require(
                        d.get("allows_install") is not False,
                        "Installation disabled on " + d["id"],
                    )
                if op in ("reinstall", "scan") or v in TOOLS and op == "install":
                    require(
                        d.get("allows_install") is not None,
                        "Update the student kit first",
                    )
                if op == "check":
                    d["previous"] = d["checks"].pop(p, None) or d.get("previous")
                queue(db, d, op, p, payload)
            if (
                sim
                and before["status"] == "Failed"
                and diagnose(d, p, time.time())["status"] == "Ready"
            ):
                log(lab, "Reference restored", d["id"], ", ".join(before["blockers"]))
        lab["reviewed"] = [
            k for k in lab["reviewed"] if k in analyse(lab, time.time())["groups"]
        ]
    log(lab, op, ", ".join(a.ids), v)
    return lab
