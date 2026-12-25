import json
import os
from pathlib import Path, PureWindowsPath
import re
import tempfile
from datetime import datetime, timezone
from uuid import uuid4

ROOT = Path(os.environ["LOCALAPPDATA"]) / "DeskState"
LIMIT = 2_000_000


def now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def workspace(name, monitors, windows):
    return dict(version=1, id=uuid4().hex, name=name, captured=now(), modified=now(),
                color="#3266DE", icon="▦", imported=False, monitors=monitors, windows=windows)


def require(condition):
    if not condition:
        raise ValueError("Invalid or unsupported DeskState workspace")


def label(value, length=100):
    require(type(value) is str and value.strip() and value.isprintable() and len(value) <= length)


def rectangle(r):
    require(type(r) is list and len(r) == 4 and
            all(type(i) is int and abs(i) <= 200000 for i in r) and min(r[2:]) > 0)


def validate(d):
    require(type(d) is dict and set(d) == set(workspace("", [], [])))
    require(type(d["version"]) is int and d["version"] == 1 and type(d["imported"]) is bool)
    label(d["name"])
    label(d["icon"], 4)
    require(re.fullmatch("[0-9a-f]{32}", d["id"]) and re.fullmatch("#[0-9a-fA-F]{6}", d["color"]))
    for key in ("captured", "modified"):
        require(datetime.fromisoformat(d[key]).tzinfo is not None)
    ids = set()
    require(type(d["monitors"]) is list and 1 <= len(d["monitors"]) <= 64)
    for m in d["monitors"]:
        require(type(m) is dict and set(m) == {"device", "bounds", "work", "primary"})
        label(m["device"])
        require(m["device"] not in ids and type(m["primary"]) is bool)
        ids.add(m["device"])
        rectangle(m["bounds"])
        rectangle(m["work"])
    require(type(d["windows"]) is list and 1 <= len(d["windows"]) <= 512)
    for w in d["windows"]:
        require(type(w) is dict and set(w) - {"folder"} == {"exe", "class", "rect", "state", "device"})
        if "folder" in w:
            from .adapters import adapter
            adapter(w)
            folder = w["folder"]
            label(folder, 1024)
            f = PureWindowsPath(folder)
            require(re.match(r"^[A-Za-z]:\\", folder) and str(f) == folder and
                    not re.search(r'[:*?"<>|]', folder[2:]) and
                    all(part == part.rstrip(" .") and not reserved(part) for part in f.parts[1:]))
        label(w["class"], 256)
        label(w["exe"], 1024)
        p = PureWindowsPath(w["exe"])
        require(re.match(r"^[A-Za-z]:\\", w["exe"]) and p.suffix.lower() == ".exe"
                and str(p) == w["exe"] and ".." not in p.parts
                and not re.search(r'[:*?"<>|]', w["exe"][2:])
                and all(part == part.rstrip(" .") and not reserved(part)
                        for part in p.parts[1:]))
        require(w["device"] in ids and w["state"] in ("normal", "maximized", "minimized"))
        rectangle(w["rect"])
    return d


def reserved(part):
    if hasattr(os.path, "isreserved"):
        return os.path.isreserved(part)
    return PureWindowsPath(part).is_reserved()


def read(path):
    with Path(path).open("rb") as f:
        data = f.read(LIMIT + 1)
    require(len(data) <= LIMIT)
    return validate(json.loads(data.decode("utf-8")))


def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
    try:
        with tmp.open("wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def save(d, root=None):
    root = root or ROOT
    validate(d)
    path = root / "workspaces" / (d["id"] + ".json")
    data = json.dumps(d, ensure_ascii=False, indent=2).encode()
    require(len(data) <= LIMIT)
    if path.exists():
        read(path)
        atomic(path.with_suffix(".bak"), path.read_bytes())
    atomic(path, data)
    return path
