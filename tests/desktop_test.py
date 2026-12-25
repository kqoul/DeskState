"""Run a GUI test script and disposable window on a private Win32 desktop."""
import ctypes
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import uuid

import win32process
import win32event


def run():
    user = ctypes.windll.user32
    user.CreateDesktopW.restype = ctypes.c_void_p
    name = "DeskState" + uuid.uuid4().hex
    desktop = user.CreateDesktopW(name, None, None, 0, 0x1ff, None)
    if not desktop:
        raise OSError("Cannot create test desktop")
    info = win32process.STARTUPINFO()
    info.lpDesktop = name

    def start(args):
        return win32process.CreateProcess(None, subprocess.list2cmdline(args), None, None,
                                          False, 0x08000000, None, None, info)[0]

    with tempfile.TemporaryDirectory() as folder:
        log = Path(folder) / "result.txt"
        fixture = start([sys.executable, "-m", "tests.native_smoke", name, "long"])
        test = start([shutil.which("pwsh"), "-NoProfile", "-File", "tests/ui_smoke.ps1",
                      str(Path(sys.argv[1]).resolve()), str(log)])
        if win32event.WaitForSingleObject(test, 60000) != 0:
            raise TimeoutError("UI test timed out")
        print(log.read_text(encoding="utf-8"))
        if win32process.GetExitCodeProcess(test):
            raise RuntimeError("UI test failed")


if __name__ == "__main__":
    run()
