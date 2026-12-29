import base64
import re
import time

from catalog import DATA, digest


def valid(name):
    return bool(
        re.fullmatch(r"[a-zA-Z0-9_-]{1,60}\.(csv|json|txt|pdf)", name)
    ) and name.split(".")[0].upper() not in {
        "CON",
        "PRN",
        "AUX",
        "NUL",
        *(f"{p}{i}" for p in ("COM", "LPT") for i in range(10)),
    }


def deliver(root, data, restore=False):
    if restore:
        raw = data["code"].encode()
        name = "exercise.txt"
    else:
        raw = base64.b64decode(data["content"], validate=True)
        name = data["name"]
    if not valid(name) or len(raw) > 512000 or digest(raw) != data["hash"]:
        raise ValueError("Invalid file or checksum")
    if name == "marks.csv" and raw == DATA and not (root / name).exists():
        target = root / name
    else:
        path = root / (("restore-" if restore else "delivery-") + str(time.time_ns()))
        path.mkdir()
        target = path / name
    with target.open("xb") as handle:
        handle.write(raw)
    if digest(target.read_bytes()) != data["hash"]:
        raise ValueError("Integrity check failed")
    return "Verified " + str(target.relative_to(root))


def valid_relative(name):
    parts = name.split("/")
    if len(name) > 160 or len(parts) > 6:
        return False
    stem, dot, ext = parts[-1].rpartition(".")
    if not dot or ext not in {"txt", "csv", "json", "pdf"}:
        return False
    return all(
        re.fullmatch(r"[a-zA-Z0-9_-][a-zA-Z0-9 _-]{0,59}", part)
        and not part.endswith(" ")
        and not re.fullmatch(r"CON|PRN|AUX|NUL|COM[0-9]|LPT[0-9]", part.upper())
        for part in [*parts[:-1], stem]
    )


def unpack_files(items, *, verify=True):
    if not 1 <= len(items) <= 50:
        raise ValueError("Choose 1 to 50 files")
    seen = set()
    total = 0
    for item in items:
        name = item["name"]
        if not valid_relative(name) or name.lower() in seen:
            raise ValueError("Unsupported path or duplicate filename")
        seen.add(name.lower())
        data = base64.b64decode(item["content"], validate=True)
        total += len(data)
        if total > 512000 or (verify and digest(data) != item["hash"]):
            raise ValueError("Over 500 KiB or checksum mismatch")
        yield name, data


def deliver_folder(root, items):
    import tempfile
    from pathlib import Path

    files = list(unpack_files(items))
    with tempfile.TemporaryDirectory(dir=root) as temp:
        for name, data in files:
            target = Path(temp) / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as handle:
                handle.write(data)
            if target.read_bytes() != data:
                raise ValueError("Integrity check failed")
        directory = root / ("delivery-" + str(time.time_ns()))
        Path(temp).rename(directory)
    return f"Verified {len(files)} files in {directory.name}"
