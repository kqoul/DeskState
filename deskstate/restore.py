"""Deterministic layout mapping and bounded, per-window restoration."""
import logging
from time import monotonic, sleep

from .store import validate
from .adapters import adapter


def matches(a, b):
    return a["exe"].casefold() == b["exe"].casefold() and a["class"] in ("*", b["class"])


def target(w, saved, current):
    source = next(m for m in saved if m["device"] == w["device"])
    dest = next((m for m in current if m["device"] == w["device"]), current[0])
    old, new = source["work"], dest["work"]
    r = w["rect"].copy()
    if old == new and source["device"] == dest["device"] and (
        old[0] - 16 <= r[0] < old[0] + old[2] - 32 and
        old[1] - 16 <= r[1] < old[1] + old[3] - 32
    ):
        return r
    for i in (0, 1):
        scale = new[i+2] / old[i+2]
        size = min(new[i+2], max(64, round(r[i+2] * scale)))
        offset = round((r[i] - old[i]) * scale)
        r[i] = new[i] + max(0, min(offset, new[i+2] - size))
        r[i+2] = size
    return r


def restore(d, backend, approved=False, progress=lambda *args: None, timeout=8,
            cancelled=lambda: False):
    validate(d)
    if d["imported"] and not approved:
        raise PermissionError("Review imported applications before restoring")
    screens = backend.displays()
    live = backend.scan()
    used, attempted = set(), set()
    results = []
    for index, w in enumerate(d["windows"], 1):
        if cancelled():
            results.append([w["exe"], "Skipped · cancelled"])
            continue
        path = w["exe"].casefold()
        app = adapter(w)
        key = (path, w.get("folder", "").casefold())
        rect = target(w, d["monitors"], screens)
        progress(index - 1, w["exe"])

        def candidate():
            options = [h for h, item in live.items() if h not in used and matches(w, item)
                       and app.accepts(h, w)]
            return min(options, key=lambda h: (
                live[h]["device"] != w["device"],
                sum(abs(a-b) for a, b in zip(live[h]["rect"], rect))), default=None)

        try:
            h = candidate()
            if h is None:
                live = backend.scan()
                h = candidate()
            if h is None and (key in attempted or "folder" not in w and any(
                    item["exe"].casefold() == path for item in live.values())):
                status = "Skipped · no additional matching window"
            else:
                action = "Reused"
                if h is None:
                    attempted.add(key)
                    if cancelled():
                        raise InterruptedError
                    backend.launch(w)
                    action = "Launched"
                    deadline = monotonic() + timeout
                    while h is None and monotonic() < deadline:
                        sleep(0.2)
                        if cancelled():
                            raise InterruptedError
                        live = backend.scan()
                        h = candidate()
                    if h is None:
                        raise TimeoutError("No matching window appeared")
                used.add(h)
                if cancelled():
                    raise InterruptedError
                backend.place(h, w, rect)
                status = "Success · " + action
        except InterruptedError:
            status = "Skipped · cancelled"
        except Exception as exc:
            logging.warning("Restore item %d failed (%s)", index, type(exc).__name__)
            status = f"Failed · {type(exc).__name__} {exc}"
        results.append([w["exe"], status])
        progress(index, status)
    return results
