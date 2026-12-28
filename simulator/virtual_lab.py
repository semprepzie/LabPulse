import random
import time

from catalog import NEEDS, PACKAGES, STARTER, digest

FAULTS = [
    "Missing pandas",
    "Incompatible numpy",
    "Missing dataset",
    "Missing compiler",
    "SyntaxError",
    "ZeroDivisionError",
    "Incorrect output",
    "Help request",
    "CPU overload",
    "Memory pressure",
    "Low disk",
    "Lost heartbeat",
    "Group disconnection",
    "Database unavailable",
    "Output file blocked",
    "Interrupted practical",
    "Delivery failure",
    "Recover system",
    "Correct code",
]
SCENARIOS = [
    "Coding vs system fault",
    "Practical-specific readiness",
    "Missing reports",
    "Workspace rescue",
    "Intelligent allocation",
    "Shared incident",
    "Repair optimisation",
    "Incorrect output",
]


def seat(uid):
    return {
        "id": uid,
        "alias": "",
        "seen": 0,
        "metrics": {},
        "caps": {},
        "checks": {},
        "run": {},
        "help": "",
        "history": [],
        "faults": [],
        "attempts": 0,
    }


def base():
    return {
        "start": time.time(),
        "practical": "python",
        "required": 3,
        "seats": [],
        "events": [],
        "paused": False,
        "speed": 1,
        "seed": 42,
        "tick": 0,
        "reviewed": [],
        "requests": {},
        "reserved": [],
        "threshold": 3,
    }


def log(lab, action, pc="", detail=""):
    lab["events"].insert(
        0,
        {
            "time": time.time(),
            "action": action,
            "pc": pc,
            "detail": detail,
            "practical": lab["practical"],
        },
    )
    del lab["events"][1000:]


def validate(d, p):
    if "offline" in d["faults"]:
        return
    stages = []
    for name in [*NEEDS[p], "Disk space", "Execution", "Output file", "Verification"]:
        bad = (
            name in d["faults"]
            or name in PACKAGES
            and d["caps"].get(name) != PACKAGES[name]
        )
        skip = name in ["Execution", "Output file", "Verification"] and any(
            t["state"] == "FAIL" for t in stages
        )
        state = "SKIPPED" if skip else "FAIL" if bad else "PASS"
        stages.append(
            {
                "name": name,
                "state": state,
                "evidence": "Simulated • "
                + ("unavailable or incompatible" if state == "FAIL" else state),
            }
        )
    d["checks"][p] = {
        "stages": stages,
        "ms": 80 + int(d["id"][-2:]),
        "time": time.time(),
    }


def repair(d, name):
    if name in PACKAGES:
        d["caps"][name] = PACKAGES[name]
    if name in d["faults"]:
        d["faults"].remove(name)
    if name == "marks.csv":
        d["delivery"] = "Verified"
    if name == "Disk space":
        d["metrics"]["free"] = 45


def inject(d, f, p):
    m = d["metrics"]
    faults = set(d["faults"])
    if f == "Missing pandas":
        d["caps"].pop("pandas", None)
    elif f == "Incompatible numpy":
        d["caps"]["numpy"] = "1.0"
    elif f == "Missing dataset":
        faults.add("marks.csv")
        d["delivery"] = "Missing"
    elif f == "Missing compiler":
        faults.update(["C compiler","C++ compiler", "javac"])
    elif f in ("SyntaxError", "ZeroDivisionError", "Incorrect output"):
        d["run"] = {
            "error": f,
            "output": "49" if f == "Incorrect output" else "",
            "message": f,
            "line": 2,
            "time": time.time(),
        }
        d["attempts"] += 1
    elif f == "Help request":
        d["help"] = "Requested"
        d["question"] = "Please review my practical."
        d["asked"] = time.time()
    elif f == "CPU overload":
        m["cpu"] = 98
    elif f == "Memory pressure":
        m["ram"] = 97
    elif f == "Low disk":
        m["free"] = 0.1
        faults.add("Disk space")
    elif f in ("Lost heartbeat", "Group disconnection"):
        faults.add("offline")
        d["seen"] = 0
    elif f == "Database unavailable":
        faults.add("sqlite3")
    elif f == "Output file blocked":
        faults.add("Output file")
    elif f == "Interrupted practical":
        faults.add("Execution")
    elif f == "Delivery failure":
        d["delivery"] = "Failed"
        faults.add("marks.csv")
    elif f == "Correct code":
        d["run"] = {"error": "", "output": "50", "time": time.time()}
        d["attempts"] = 0
    elif f == "Recover system":
        d["caps"].update(PACKAGES)
        faults.clear()
        d["seen"] = time.time()
        m.update(cpu=16, ram=40, free=45)
        d["delivery"] = "Verified"
    d["faults"] = sorted(faults)
    if f not in (
        "SyntaxError",
        "ZeroDivisionError",
        "Incorrect output",
        "Correct code",
        "Help request",
        "CPU overload",
        "Memory pressure",
    ):
        d["checks"].clear()
    validate(d, p)


def tick(lab, now):
    if not lab["paused"]:
        lab["tick"] += lab["speed"]
    rng = random.Random(lab["seed"] + lab["tick"])
    for d in lab["seats"]:
        if "offline" in d["faults"]:
            continue
        d["seen"] = now
        if lab["paused"]:
            continue
        m = d["metrics"]
        if m["cpu"] < 90:
            m["cpu"] = rng.randint(7, 53)
        if m["ram"] < 90:
            m["ram"] = rng.randint(30, 68)
        d["history"] = (d["history"] + [m.copy()])[-20:]


def build(count=10, seed=42, scenario=0):
    lab = base()
    if scenario:
        count = [10, 10, 12, 5, 2, 20, 10, 5][scenario - 1]
    lab.update(seed=seed, required=max(1, count - 2), scenario=scenario)
    if scenario in (1, 6, 7):
        lab["practical"] = "pandas"
    if scenario == 3:
        lab["required"] = 11
    if scenario == 5:
        lab.update(required=2, requests={"Student A": "python", "Student B": "java"})
    for i in range(1, count + 1):
        d = seat(f"SIM-{i:02}")
        d.update(
            caps={**PACKAGES, "Python": "3.12", "OS": "Windows 11", "arch": "AMD64"},
            metrics={"cpu": 0, "ram": 0, "free": 45},
            alias=f"Student {i:02}",
            delivery="Verified",
        )
        lab["seats"].append(d)
        if (
            scenario in (1, 2)
            and i in (2, 3)
            or scenario == 6
            or scenario == 7
            and i <= 6
        ):
            inject(d, FAULTS[0], lab["practical"])
        if scenario == 7 and i >= 5:
            inject(d, FAULTS[2], lab["practical"])
        if scenario == 1 and i == 1:
            inject(d, "SyntaxError", lab["practical"])
        if scenario == 3 and i > 10:
            inject(d, "Missing dataset", "python")
        if scenario == 4 and i == 1:
            d["checkpoint"] = {
                "code": STARTER,
                "hash": digest(STARTER.encode()),
                "time": time.time(),
                "practical": "python",
                "alias": d["alias"],
            }
            log(lab, "Checkpoint saved", d["id"])
            inject(d, "Lost heartbeat", "python")
        if scenario == 5 and i == 2:
            inject(d, "Missing compiler", "java")
        if scenario == 8 and i == 1:
            inject(d, "Incorrect output", "python")
        if d["run"].get("error"):
            log(lab, "Student exercise", d["id"], d["run"]["error"])
            from backend.analytics import record_run
            from backend.engine import diagnose

            d["seen"] = time.time()
            record_run(lab, d, diagnose(d, lab["practical"], time.time()))
        if scenario == 5:
            validate(d, "java")
        validate(d, lab["practical"])
    tick(lab, time.time())
    log(
        lab,
        SCENARIOS[scenario - 1] if scenario else "Virtual lab created",
        detail=f"{count} simulated computers",
    )
    return lab
