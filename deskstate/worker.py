"""One UTF-8 JSON request per process. Progress and reply use separate lines."""
import json
import msvcrt
from pathlib import Path
import sys

import win32pipe

from deskstate import library, native, store
from deskstate.restore import restore


def emit(**values):
    print(json.dumps(values), flush=True)


def cancelled():
    # The parent writes a byte on cancellation. A broken pipe means it exited.
    try:
        return win32pipe.PeekNamedPipe(msvcrt.get_osfhandle(0), 0)[1] > 0
    except OSError:
        return True


def capture(only_pid=None):
    windows = native.scan(only_pid)
    titles = []
    for h in windows:
        try:
            titles.append(native.gui.GetWindowText(h)[:300])
        except native.gui.error:
            titles.append("")
    return dict(doc=store.workspace("", native.displays(), list(windows.values())), titles=titles)


def handle(request):
    op = request["op"]
    if op == "capture":
        return capture()
    if op == "list":
        docs = []
        invalid = 0
        for path in (store.ROOT / "workspaces").glob("*.json"):
            try:
                doc = store.read(path)
                store.require(path.stem == doc["id"])
                docs.append(doc)
            except (ValueError, TypeError, OSError, RecursionError):
                invalid += 1
        return dict(docs=docs, invalid=invalid)
    if op == "import":
        return dict(doc=library.load_external(request["path"]))
    d = store.validate(request["doc"])
    if op == "save":
        path = store.ROOT / "workspaces" / (d["id"] + ".json")
        if path.exists():
            previous = store.read(path)
            if previous["modified"] != d["modified"]:
                raise ValueError("This workspace changed. Refresh the list and try again.")
            d["imported"] |= previous["imported"]
        d["modified"] = store.now()
        store.save(d)
        return dict(doc=d)
    if op == "delete":
        library.remove(d)
        return {}
    if op == "export":
        library.export(d, request["path"])
        return {}
    if op == "restore":
        return dict(rows=restore(d, native, approved=request.get("approved") is True,
                                 progress=lambda n, text: emit(step=n, text=text),
                                 cancelled=cancelled))
    raise ValueError("Unknown operation")


def main():
    native.dpi()
    try:
        request = json.loads(sys.stdin.buffer.readline())
        emit(**handle(request))
    except Exception as exc:
        emit(error=str(exc) or type(exc).__name__)


if __name__ == "__main__":
    main()
