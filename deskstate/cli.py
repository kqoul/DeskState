import argparse
import sys
from pathlib import Path

from . import store, native, library
from .restore import restore


def lookup(query):
    docs = []
    for p in (store.ROOT / "workspaces").glob("*.json"):
        try:
            docs.append(store.read(p))
        except Exception:
            print(f"Unreadable workspace {p.name}", file=sys.stderr)
    if query is None:
        return docs
    found = [d for d in docs if query == d["id"] or query.casefold() == d["name"].casefold()]
    if len(found) != 1:
        raise ValueError("No unique match. Use an ID from deskstate list.")
    return found[0]


def main(args):
    parser = argparse.ArgumentParser(prog="deskstate")
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("list")
    for name in ["info", "restore", "delete", "capture", "export", "import"]:
        sub = commands.add_parser(name)
        sub.add_argument("name")
        if name == "export":
            sub.add_argument("path", nargs="?")
    a = parser.parse_args(args)
    native.dpi()
    try:
        if a.action == "list":
            for d in lookup(None):
                print(d["id"], d["name"], len(d["windows"]))
            return 0
        if a.action == "import":
            print(store.save(library.load_external(a.name)))
            return 0
        if a.action == "capture":
            d = native.capture(a.name)
            for i, w in enumerate(d["windows"], 1):
                print(i, w["exe"], w["rect"], w["state"])
            if not d["windows"]:
                raise ValueError("No manageable windows")
            excluded = set(map(int, input("Exclude window numbers separated by spaces, or Enter for all: ").split()))
            d["windows"] = [w for i, w in enumerate(d["windows"], 1) if i not in excluded]
            if input("Save selected windows? [y/N] ").lower() == "y":
                print(store.save(d))
            return 0
        d = lookup(a.name)
        if a.action == "info":
            import json
            print(json.dumps(d, indent=2))
        elif a.action == "delete":
            if input(f"Delete {d['name']} and backup? [y/N] ").lower() == "y":
                library.remove(d)
        elif a.action == "export":
            path = a.path or (d["id"] + ".json")
            library.export(d, path)
            print(path)
        elif a.action == "restore":
            if d["imported"]:
                print(library.review(d))
                if input("Allow this restore? [y/N] ").lower() != "y":
                    return 1
            from PySide6.QtCore import QSettings
            rows = restore(d, native, approved=True, progress=lambda n, s: print(n, s))
            library.record(QSettings("DeskState", "DeskState"), d, rows)
            return int(any(s.startswith("Failed") for _, s in rows))
        return 0
    except Exception as exc:
        print(f"DeskState: {exc}", file=sys.stderr)
        return 1
