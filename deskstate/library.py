from copy import deepcopy
import json
from pathlib import Path
from uuid import uuid4

from . import store


def clone(d, imported=False):
    return dict(deepcopy(d), id=uuid4().hex, imported=imported or d["imported"],
                modified=store.now())


def load_external(path):
    return clone(store.read(path), True)


def export(d, path):
    path = Path(path)
    if path.suffix.lower() != ".json" or path.resolve().is_relative_to(store.ROOT.resolve()):
        raise ValueError("Choose a .json file outside DeskState storage")
    with path.open("x", encoding="utf-8") as out:
        json.dump(dict(d, imported=True), out, indent=2, ensure_ascii=False)


def remove(d):
    path = store.ROOT / "workspaces" / (store.validate(d)["id"] + ".json")
    if store.read(path) != d:
        raise ValueError("Workspace changed. Refresh before deleting.")
    path.unlink()
    path.with_suffix(".bak").unlink(missing_ok=True)


def review(d):
    return "Imported workspace. Only continue if you trust every executable.\n\n" + "\n".join(
        dict.fromkeys(w["exe"] + ("  →  " + w["folder"] if "folder" in w else "") for w in d["windows"]))


def record(d, rows):
    import winreg
    from datetime import datetime
    entry = dict(id=d["id"], name=d["name"], date=datetime.now().isoformat(), rows=rows)
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, r"Software\DeskState\DeskState",
                            access=winreg.KEY_READ | winreg.KEY_WRITE) as settings:
        try:
            history = json.loads(winreg.QueryValueEx(settings, "history")[0])
        except (FileNotFoundError, json.JSONDecodeError):
            history = []
        winreg.SetValueEx(settings, "history", 0, winreg.REG_SZ, json.dumps([entry] + history[:49]))
