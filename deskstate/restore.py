from .store import validate


def matches(a, b):
    return a["exe"].casefold() == b["exe"].casefold() and a["class"] == b["class"]


def restore(d, backend):
    validate(d)
    if d["imported"]:
        raise PermissionError("Review imported applications before restoring")
    live = backend.scan()
    for w in d["windows"]:
        h = next((h for h, candidate in live.items() if matches(w, candidate)), None)
        if h is None:
            backend.launch(w)
        else:
            live.pop(h)
            backend.place(h, w, w["rect"])
