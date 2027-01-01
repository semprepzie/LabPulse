import os
import secrets
import tempfile
import time

from fastapi.testclient import TestClient

home = tempfile.TemporaryDirectory()
os.environ["LAB_HOME"] = home.name
os.environ.pop("LAB_POSTGRES_URL", None)
os.environ["LAB_PASSWORD"] = secrets.token_urlsafe(24)
from sqlalchemy.orm.attributes import flag_modified

from agent.practical import exercise
from backend.main import app
from backend.storage import Lab, tx
from catalog import NEEDS


def test_lifecycle():
    c = TestClient(app, headers={"X-LabPulse": "faculty"})

    def action(op, mode="real", **kw):
        return c.post("/api/action", json=dict(action=op, mode=mode, **kw))

    def state(mode="real"):
        return c.get("/api/state?mode=" + mode).json()

    assert c.get("/api/state").status_code == 401
    assert c.post(
        "/api/login", json={"password": os.environ["LAB_PASSWORD"]}
    ).is_success

    def register():
        code = c.post("/api/pairing").json()["code"]
        return c.post("/api/register", json={"code": code, "installation": "a" * 25})

    assert not state()["seats"]
    pc = register().json()
    assert register().status_code == 409
    header = {"Authorization": "Bearer " + pc["token"]}
    ids = [pc["id"]]

    def post(path, **data):
        if path == "student":
            data["session"] = state()["start"]
        return c.post("/api/" + path, headers=header, json=data)

    def beat(i):
        return post(
            "heartbeat",
            seq=i,
            caps={},
            metrics={
                "cpu": 1,
                "ram": 2,
                "free": 50,
                "disk": 3,
                "available": 4,
                "uptime": 60,
            },
        )

    report = {
        "name": "test.py",
        "source": "Student",
        "status": "Review",
        "code": "private source",
    }
    assert post("lab-run", **report).status_code == 403
    assert beat(1).status_code == 403
    assert action("approve", ids=ids).is_success
    assert beat(1).is_success
    assert post("lab-run", **report).is_success
    url = "/api/lab-run?pc=" + pc["id"]
    assert TestClient(app).get(url).status_code == 401
    assert c.get(url).json()["code"] == report["code"]
    assert report["code"] not in c.get("/api/state").text
    assert post("lab-run", **{**report, "code": "x" * 32001}).status_code == 422
    assert post("lab-run", **{**report, "status": "Clear"}).is_success
    assert c.get(url).status_code == 404
    assert beat(1).status_code == 409
    assert state()["seats"][0]["online"]
    assert action("install", value="random", confirmed=True, ids=ids).status_code == 400
    assert action("install", value="numpy", ids=ids).status_code == 400
    for _ in range(2):
        assert action("check").is_success
    assert len(state()["jobs"]) == 1
    key = beat(2).json()["task"]["id"]
    assert beat(3).json()["task"]["id"] == key
    stages = [
        {"name": n, "state": "PASS", "evidence": "unit"}
        for n in [
            *NEEDS["python"],
            "Disk space",
            "Execution",
            "Output file",
            "Verification",
        ]
    ]

    def finish():
        return post("result", id=key, ok=True, detail="OK", stages=stages)

    assert finish().is_success
    assert finish().status_code == 409
    assert state()["passed"] == 1
    with tx() as db:
        lab = db.get(Lab, "real")
        lab.data["seats"][0]["seen"] = time.time() - 16
        flag_modified(lab, "data")
    assert state()["unknown"] == 1
    assert beat(4).is_success
    assert state()["passed"] == 0
    for code, outcome in [
        ("print(49)", "Validation failed"),
        ("print(50)", "Submitted"),
    ]:
        assert post(
            "student", kind="run", practical="python", run=exercise(code)
        ).is_success
        assert (
            post("student", kind="submit", practical="python", text=code).json()[
                "message"
            ]
            == outcome
        )
        assert (
            post("student", kind="submit", practical="python", text=code).status_code
            == 409
        )
    assert action("confirm", ids=ids).is_success
    assert post(
        "student", kind="checkpoint", practical="python", text="private"
    ).is_success
    assert "private" not in str(state())
    assert action("archive").is_success
    assert c.get("/api/report?mode=real&id=1").is_success
    assert c.get("/api/report?mode=sim&id=1").status_code == 404
    for i in range(1, 9):
        assert action("reset", "sim", confirmed=True, scenario=i).is_success
        assert state("sim")["scenario"] == i
        assert len(state()["seats"]) == 1
    assert action("check").is_success
    key = beat(5).json()["task"]["id"]
    assert action("select", value="sqlite").is_success
    assert finish().status_code == 409
    assert action("new_session", confirmed=True, value="Next group").is_success
    assert state()["name"] == "Next group" and "checkpoint" not in state()["seats"][0]
    assert action("remove", ids=ids, confirmed=True).is_success
    assert beat(6).status_code == 401


def test_native_actions_are_scoped():
    from unittest.mock import patch

    import pytest
    from fastapi import HTTPException

    from backend.actions import perform
    from backend.schemas import Action
    from simulator.virtual_lab import base, seat

    lab = base()
    d = seat("PC-02")
    d.update(
        seen=time.time(),
        disabled=False,
        caps={
            "Client": "Windows",
            "WinGet": "Installed",
            "Python": "Missing",
            "Git": "2.0",
            "update.Git": "2.5",
            "java": "17",
            "Folders": "1",
        },
    )
    lab["seats"] = [d]

    def act(op, v, confirmed=True, files=None):
        return perform(
            None,
            lab,
            Action(
                action=op,
                value=v,
                mode="real",
                ids=["PC-02"],
                confirmed=confirmed,
                files=files or [],
            ),
        )

    with patch("backend.actions.queue") as queue:
        for op, v, c in [
            ("app_install", "Git", True),
            ("app_install", "Python", False),
            ("app_update", "java", True),
            ("app_remove", "Git", True),
            ("app_install", "arbitrary", True),
        ]:
            with pytest.raises(HTTPException):
                act(op, v, c)
        with pytest.raises(HTTPException):
            act("bundle", "", files=[{"name": "../a.txt", "content": "SGk="}])
        assert queue.call_count == 0
        act("app_install", "Python")
        act("app_update", "Git")
        act("bundle", "", files=[{"name": "Lab/a.txt", "content": "SGk="}])
        assert queue.call_count == 3
        assert "hash" in queue.call_args.args[-1]["files"][0]


def test_classroom_scope():
    import pytest
    from fastapi import HTTPException
    from pydantic import ValidationError

    from backend.actions import append_message
    from backend.schemas import Beat, EditorTab

    seat = {}
    for i in range(25):
        append_message(seat, "Student", str(i))
    assert len(seat["messages"]) == 20
    assert seat["messages"][0]["text"] == "5"
    with pytest.raises(HTTPException):
        append_message(seat, "Student", "X" * 501)
    with pytest.raises(ValidationError):
        EditorTab(
            name="C:/Users/private/a.py",
            errors=1,
            line=1,
            issue="Syntax error",
            active=True,
        )
    with pytest.raises(ValidationError):
        Beat(
            seq=1,
            caps={},
            metrics={
                "cpu": 1,
                "ram": 1,
                "disk": 2,
                "uptime": 12,
                "free": 5,
                "available": 3,
            },
            browser=["https://personal.invalid/"],
        )


def test_catalog_consistency():
    import re
    from pathlib import Path

    from catalog import WINDOWS_APPS

    source = (
        Path("native/core.go")
        .read_text()
        .split("var packages = map[string]string{")[1]
        .split("}")[0]
    )
    assert dict(re.findall(r'"([^"]+)":\s*"([^"]+)"', source)) == WINDOWS_APPS
