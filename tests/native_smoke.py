"""Run as python -m tests.native_smoke on an interactive Windows worker."""
import ctypes as ct
import os
import subprocess
import sys
import time
import uuid


def fixture():
    user = ct.windll.user32
    user.OpenDesktopW.restype = ct.c_void_p
    desktop = user.OpenDesktopW(sys.argv[1], 0, False, 0x1ff)
    assert desktop and user.SetThreadDesktop(ct.c_void_p(desktop))
    import win32gui as gui
    import win32con as c
    h = gui.CreateWindow("STATIC", "Disposable", c.WS_OVERLAPPEDWINDOW | c.WS_VISIBLE,
                         40, 40, 360, 240, 0, 0, 0, None)
    print(os.getpid(), flush=True)
    until = time.monotonic() + (45 if len(sys.argv) > 2 else 10)
    while time.monotonic() < until and gui.IsWindow(h):
        gui.PumpWaitingMessages()
        time.sleep(.01)


def smoke():
    user = ct.windll.user32
    user.CreateDesktopW.restype = ct.c_void_p
    name = "DeskStateTest" + uuid.uuid4().hex
    handle = user.CreateDesktopW(name, None, None, 0, 0x1ff, None)
    if not handle or not user.SetThreadDesktop(ct.c_void_p(handle)):
        raise OSError("A private test desktop could not be created")
    from deskstate import native
    from deskstate.restore import restore
    from deskstate.store import workspace

    native.dpi()
    startup = subprocess.STARTUPINFO()
    startup.lpDesktop = name
    with subprocess.Popen([sys.executable, "-m", "tests.native_smoke", name], stdout=subprocess.PIPE,
                          startupinfo=startup) as child:
        pid = int(child.stdout.readline())
        for _ in range(100):
            live = native.scan(pid)
            if live:
                break
            time.sleep(.05)
        if not live:
            raise RuntimeError("No disposable window detected")
        h, w = next(iter(live.items()))
        try:
            class Isolated:
                displays = staticmethod(native.displays)
                scan = staticmethod(lambda: native.scan(pid))
                place = staticmethod(native.place)

            for state in ("normal", "maximized", "minimized", "normal"):
                w.update(rect=[100, 100, 420, 320], state=state)
                d = workspace("Fixture", native.displays(), [w])
                start = time.perf_counter()
                result = restore(d, Isolated)
                print(state, result[0][1], round(1000*(time.perf_counter()-start), 1), "ms")
                assert result[0][1].startswith("Success")
        finally:
            if native.win32process.GetWindowThreadProcessId(h)[1] == pid:
                native.gui.PostMessage(h, native.c.WM_CLOSE, 0, 0)


if __name__ == "__main__":
    fixture() if len(sys.argv) > 1 else smoke()
