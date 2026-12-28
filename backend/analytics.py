from collections import Counter, defaultdict


def concepts(events):
    by_error = defaultdict(lambda: {"students": set(), "attempts": 0})
    for e in events:
        if e.get("concept"):
            group = by_error[e["concept"]]
            group["students"].add(e.get("alias") or e["pc"])
            group["attempts"] += 1
    return [
        {"concept": k, "students": len(v["students"]), "attempts": v["attempts"]}
        for k, v in by_error.items()
    ]


def session_stats(lab, data):
    events = lab["events"]
    counts = Counter(e["action"] for e in events)
    return {
        "concepts": concepts(events),
        "errors": dict(Counter(e["detail"] for e in events if e.get("exerciseError"))),
        "requested": counts["help request"] + counts["student request"],
        "resolved": sum(
            e["action"] == "help" and e["detail"] == "Resolved" for e in events
        ),
        "repaired": counts["Reference restored"],
        "shared": sum(len(v) > 1 for v in data["groups"].values()),
    }


def record_run(lab, d, diagnosis):
    e = lab["events"][0]
    e["alias"] = d["alias"]
    if d["run"].get("error"):
        e["exerciseError"] = True
        e["detail"] = d["run"]["error"]
        if diagnosis["cause"] == "Probable programming error":
            e["concept"] = diagnosis["hint"]


def warnings(d):
    out = []
    recent = d["history"][-13:]
    for name in ("cpu", "ram"):
        if len(recent) >= 13 and all(m.get(name, 0) > 90 for m in recent):
            out.append(name.upper() + " over 90% for 13 readings")
    if d["metrics"].get("disk", 0) > 95 or d["metrics"].get("free", 1) < 0.5:
        out.append("Low disk space")
    return out
