import os
import secrets
import tempfile
import time

from fastapi.testclient import TestClient

home = tempfile.TemporaryDirectory()
os.environ["LAB_HOME"] = home.name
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

    assert beat(1).status_code == 403
    assert action("approve", ids=ids).is_success
    assert beat(1).is_success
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
