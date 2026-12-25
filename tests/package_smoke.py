"""Verify that a freshly built package starts and closes normally."""
import os
from pathlib import Path
import subprocess
import tempfile
import time
import zipfile

import psutil
import win32gui
import win32process

with tempfile.TemporaryDirectory() as root:
    with zipfile.ZipFile("dist/DeskState-win-x64.zip") as archive:
        archive.extractall(root)
    exe = Path(root) / "DeskState" / "DeskState.exe"
    for resource in ("Engine/Engine.exe", "MainWindow.xbf", "Views/Editor.xbf", "DeskState.pri"):
        assert (exe.parent / resource).is_file(), resource
    proc = subprocess.Popen([str(exe)], env=dict(os.environ, LOCALAPPDATA=root))
    deadline = time.monotonic() + 45
    while proc.poll() is None and time.monotonic() < deadline:
        pids = {proc.pid, *(p.pid for p in psutil.Process(proc.pid).children(recursive=True))}
        found = []

        def visit(h, _):
            if (win32process.GetWindowThreadProcessId(h)[1] in pids and
                    win32gui.IsWindowVisible(h) and win32gui.GetWindowText(h) == "DeskState"):
                found.append(h)
            return True

        win32gui.EnumWindows(visit, None)
        if found:
            time.sleep(2)
            if win32process.GetWindowThreadProcessId(found[0])[1] in pids:
                win32gui.PostMessage(found[0], 0x10, 0, 0)
            assert proc.wait(timeout=15) == 0
            print("Packaged GUI opened and closed successfully")
            break
        time.sleep(.2)
    else:
        raise RuntimeError("Packaged window did not appear")
