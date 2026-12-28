import base64
import time

import pytest

from agent.files import deliver
from agent.practical import exercise, initialise, install, reference
from backend.engine import allocate, analyse, capacity, matching
from catalog import digest
from simulator.virtual_lab import build, inject, repair, validate


@pytest.mark.parametrize(
    "p,u,expected",
    [(10, 0, "INSUFFICIENT CAPACITY"), (10, 2, "RECHECK REQUIRED"), (11, 1, "READY")],
)
def test_capacity(p, u, expected):
    assert capacity(p, u, 11)["decision"] == expected


def test_matching():
    assert matching({"A": ["1", "2"], "B": ["1"]}) == {"A": "2", "B": "1"}
    l = build(scenario=5)
    assert allocate(l["seats"], l["requests"], [], time.time())["assignments"] == {
        "Student A": "SIM-02",
        "Student B": "SIM-01",
    }


def test_group():
    l = build(scenario=6)
    for _ in range(2):
        data = analyse(l, time.time())
        assert (
            list(data["groups"]) == ["pandas"] and len(data["groups"]["pandas"]) == 20
        )
    repair(l["seats"][0], "pandas")
    validate(l["seats"][0], "pandas")
    assert len(analyse(l, time.time())["groups"]["pandas"]) == 19


def test_diagnosis():
    data = analyse(build(scenario=1), time.time())
    assert data["seats"][0]["cause"] == "Probable programming error"
    assert data["seats"][1]["cause"] == "Missing or incompatible dependency"
    assert (
        analyse(build(scenario=1), time.time() + 16)["seats"][0]["cause"]
        == "Unknown cause"
    )


def test_overlap():
    plan = analyse(build(scenario=7), time.time())["plan"]
    assert plan["individual"] == {"pandas": 4, "marks.csv": 4}
    assert len(plan["actions"]) == 2 and plan["estimated"] == 10


@pytest.mark.parametrize("n", [5, 10, 20, 30, 60])
def test_seed_reset(n):
    lab = build(n)
    inject(lab["seats"][0], "Low disk", "python")
    assert analyse(lab, time.time())["passed"] == n - 1
    assert analyse(build(n), time.time())["passed"] == n


@pytest.mark.parametrize(
    "code,result",
    [
        ("print(50)", ""),
        ("print(1/0)", "ZeroDivisionError"),
        ("print(49)", "Incorrect output"),
        ("print(1+ )", "SyntaxError"),
        ("print(x)", "NameError"),
        ("print(__import__('os'))", "ValueError"),
        ("import os", "ValueError"),
        ("print([1]*100000000)", "TypeError"),
        ("print(1**9999999)", "ValueError"),
        ("", "Missing output"),
    ],
)
def test_exercise(code, result):
    assert exercise(code)["error"] == result


def test_references(tmp_path):
    initialise(tmp_path)
    for p in ("python", "sqlite"):
        assert all(t["state"] == "PASS" for t in reference(tmp_path, p)["stages"])
    checks = reference(tmp_path, "pandas")["stages"]
    assert checks[1]["state"] == "FAIL" and checks[-1]["state"] == "SKIPPED"
    (tmp_path / "marks.csv").write_bytes(b"wrong")
    assert reference(tmp_path, "python")["stages"][1]["state"] == "FAIL"


def test_install_rejection(tmp_path):
    with pytest.raises(ValueError):
        install(tmp_path, "numpy;python")
    initialise(tmp_path)
    (tmp_path / "wheels").mkdir()
    with pytest.raises(FileNotFoundError):
        install(tmp_path, "pandas")


def test_recovery(tmp_path):
    item = {"code": "original", "hash": digest(b"original")}
    deliver(tmp_path, item, True)
    deliver(tmp_path, item, True)
    assert len(list(tmp_path.glob("restore-*/exercise.txt"))) == 2
    with pytest.raises(ValueError):
        deliver(tmp_path, {**item, "code": "changed"}, True)


def test_distribution(tmp_path):
    f = {
        "name": "data.txt",
        "content": base64.b64encode(b"hello").decode(),
        "hash": digest(b"hello"),
    }
    assert deliver(tmp_path, f).startswith("Verified")
    for name in ["../data.txt", "data.exe", "NUL.txt"]:
        with pytest.raises(ValueError):
            deliver(tmp_path, {**f, "name": name})
