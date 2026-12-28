"""Pure decisions over observations, shared by both sources."""

from collections import Counter, defaultdict
from itertools import combinations

from catalog import PACKAGES

from .analytics import warnings

HINT = {
    "SyntaxError": "Check punctuation and brackets.",
    "IndentationError": "Align the code block.",
    "NameError": "Check spelling and variable scope.",
    "TypeError": "Check the operand types.",
    "ValueError": "Check input conversion.",
    "IndexError": "Check list bounds.",
    "KeyError": "Check dictionary keys.",
    "ZeroDivisionError": "Check the divisor.",
    "ModuleNotFoundError": "Check the import and compare the reference environment.",
    "ImportError": "Check package versions.",
    "FileNotFoundError": "Check filename and delivery.",
    "PermissionError": "Check workspace permissions.",
    "MemoryError": "Reduce memory use.",
    "Timeout": "Check for a non-terminating loop.",
    "Compilation failure": "Check compiler diagnostics.",
    "Incorrect output": "Compare the expected and actual results.",
    "Missing output": "Print the result.",
}


def capacity(p, u, s):
    return {
        "passed": p,
        "unknown": u,
        "maximum": p + u,
        "required": s,
        "decision": "READY"
        if p >= s
        else "INSUFFICIENT CAPACITY"
        if p + u < s
        else "RECHECK REQUIRED",
    }


def diagnose(seat, practical, now):
    online = now - seat["seen"] < 15 and not seat.get("disabled")
    report = seat["checks"].get(practical) if online else None
    stages = report["stages"] if report else []
    blockers = [r["name"] for r in stages if r["state"] == "FAIL"]
    status = (
        "Failed"
        if blockers
        else "Ready"
        if stages and all(r["state"] == "PASS" for r in stages)
        else "Unknown"
    )
    result = seat.get("run", {})
    error = result.get("error", "")
    cause = "Unknown cause"
    if blockers:
        b = blockers[0]
        cause = (
            "Missing or incompatible dependency"
            if b in PACKAGES
            else "Dataset distribution problem"
            if b == "marks.csv"
            else "File permission problem"
            if b == "Output file"
            else "Resource limitation"
            if b == "Disk space"
            else "Environment configuration problem"
        )
    elif status == "Ready":
        if not error:
            cause = "Reference verified"
        elif error in HINT and error not in (
            "Timeout",
            "MemoryError",
            "PermissionError",
            "ImportError",
            "ModuleNotFoundError",
        ):
            cause = "Probable programming error"
    return {
        "online": bool(online),
        "status": status,
        "blockers": blockers,
        "cause": cause,
        "hint": HINT.get(error, "Inspect the reference evidence and recheck."),
    }


def matching(candidates):
    owner = {}

    def visit(student, seen):
        for pc in candidates[student]:
            if pc in seen:
                continue
            seen.add(pc)
            if pc not in owner or visit(owner[pc], seen):
                owner[pc] = student
                return True
        return False

    for student in candidates:
        visit(student, set())
    return {student: pc for pc, student in owner.items()}


def allocate(seats, requests, reserved, now):
    edges = {}
    possible = {}
    for name, practical in requests.items():
        edges[name] = []
        possible[name] = []
        for s in sorted(seats, key=lambda x: x["alias"] != name):
            if s["id"] in reserved:
                continue
            status = diagnose(s, practical, now)["status"]
            if status == "Ready":
                edges[name].append(s["id"])
            if status != "Failed":
                possible[name].append(s["id"])
    actual = matching(edges)
    return dict(
        assignments=actual,
        options=edges,
        **capacity(len(actual), len(matching(possible)) - len(actual), len(requests)),
    )


def plan(seats, need):
    passed = sum(s["status"] == "Ready" for s in seats)
    sets = [set(s["blockers"]) for s in seats if s["blockers"]]
    actions = sorted(set.union(set(), *sets))

    def gain(combo):
        return sum(b.issubset(combo) for b in sets)

    best = ()
    if passed < need:
        for n in range(1, len(actions) + 1):
            best = max(combinations(actions, n), key=gain)
            if gain(best) + passed >= need:
                break
    return {
        "actions": best,
        "estimated": passed + gain(best),
        "individual": {a: gain([a]) for a in actions},
    }


def analyse(lab, now):
    seats = []
    groups = defaultdict(list)
    for device in lab["seats"]:
        seat = {**device, **diagnose(device, lab["practical"], now)}
        seat["warnings"] = warnings(device) if seat["online"] else []
        seats.append(seat)
        for b in seat["blockers"]:
            groups[b].append(seat["id"])
    counts = Counter(s["status"] for s in seats)
    return dict(
        seats=seats,
        groups=groups,
        plan=plan(seats, lab["required"]),
        **capacity(counts["Ready"], counts["Unknown"], lab["required"]),
    )
