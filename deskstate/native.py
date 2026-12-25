"""Win32 boundary. Rectangles use physical screen x, y, width, height."""
import ctypes as ct
from functools import lru_cache
import logging
import os
from pathlib import Path
import subprocess

import psutil
import win32api as api
import win32con as c
import win32gui as gui
import win32process

from .store import workspace

user = ct.windll.user32
EXCLUDED = {"progman", "workerw", "shell_traywnd", "shell_secondarytraywnd",
            "windows.ui.core.corewindow", "multitaskingviewframe"}
SYSTEM = {"dwm.exe", "shellexperiencehost.exe", "startmenuexperiencehost.exe",
          "searchhost.exe", "textinputhost.exe", "lockapp.exe", "sihost.exe",
          "runtimebroker.exe", "svchost.exe", "taskhostw.exe", "deskstate.exe"}


def dpi():
    user.SetProcessDpiAwarenessContext(ct.c_void_p(-4))


def xywh(box):
    x, y, right, bottom = box
    return [x, y, right - x, bottom - y]


def monitor(handle):
    info = api.GetMonitorInfo(handle)
    return dict(device=info["Device"], primary=bool(info["Flags"] & 1),
                bounds=xywh(info["Monitor"]), work=xywh(info["Work"]))


def displays():
    return sorted([monitor(h) for h, _, _ in api.EnumDisplayMonitors()],
                  key=lambda m: not m["primary"])


def inspect_window(h, executable, only_pid=None):
    pid = win32process.GetWindowThreadProcessId(h)[1]
    if pid == os.getpid() or (only_pid is not None and pid != only_pid):
        return
    if not gui.IsWindowVisible(h) or gui.GetWindow(h, c.GW_OWNER):
        return
    if gui.GetWindowLong(h, c.GWL_EXSTYLE) & (c.WS_EX_TOOLWINDOW | c.WS_EX_NOACTIVATE):
        return
    if not gui.GetWindowLong(h, c.GWL_STYLE) & c.WS_CAPTION or not gui.GetWindowTextLength(h):
        return
    cloaked = ct.c_int()
    ct.windll.dwmapi.DwmGetWindowAttribute(ct.c_void_p(h), 14, ct.byref(cloaked), 4)
    if cloaked.value or user.IsHungAppWindow(ct.c_void_p(h)):
        return
    cls = gui.GetClassName(h)
    exe = executable(pid)
    name = Path(exe).name.lower()
    if cls.lower() in EXCLUDED or name in SYSTEM or not name.endswith(".exe"):
        return
    if name == "explorer.exe" and cls != "CabinetWClass":
        return
    m = monitor(api.MonitorFromWindow(h, c.MONITOR_DEFAULTTONEAREST))
    _, show, _, _, box = gui.GetWindowPlacement(h)
    state = {2: "minimized", 3: "maximized"}.get(show, "normal")
    rect = xywh(box)
    if min(rect[2:]) <= 0:
        return
    for axis in (0, 1):
        rect[axis] += m["work"][axis] - m["bounds"][axis]
    return {"exe": exe, "class": cls, "rect": rect, "state": state, "device": m["device"]}


def scan(only_pid=None):
    found = {}

    @lru_cache(None)
    def executable(pid):
        return psutil.Process(pid).exe()

    def visit(h, _):
        try:
            w = inspect_window(h, executable, only_pid)
            if w:
                found[h] = w
        except Exception as exc:
            logging.debug("Window unavailable (%s)", type(exc).__name__)
        return True

    gui.EnumWindows(visit, None)
    return found


def capture(name):
    return workspace(name, displays(), list(scan().values()))


def launch(w):
    path = w["exe"]
    if not Path(path).is_file():
        raise FileNotFoundError(path)
    from .adapters import adapter
    subprocess.Popen(adapter(w).arguments(w), executable=path, shell=False, cwd=str(Path(path).parent))


def place(h, w, rect):
    x, y, width, height = rect
    from .restore import matches
    current = inspect_window(h, lambda pid: psutil.Process(pid).exe())
    if not current or not matches(w, current):
        raise RuntimeError("Window changed or is unavailable")
    from .adapters import adapter
    if not adapter(w).accepts(h, w):
        raise RuntimeError("Folder changed before placement")
    gui.ShowWindow(h, c.SW_RESTORE)
    gui.SetWindowPos(h, 0, x, y, width, height, c.SWP_NOACTIVATE | c.SWP_NOZORDER)
    if w["state"] != "normal":
        gui.ShowWindow(h, 3 if w["state"] == "maximized" else 6)

    actual = inspect_window(h, lambda pid: psutil.Process(pid).exe())
    if not actual or actual["state"] != w["state"]:
        raise RuntimeError("Window did not accept its requested state")
    if any(abs(a - b) > 16 for a, b in zip(rect, actual["rect"])):
        raise RuntimeError("Window adjusted or rejected the requested bounds")
