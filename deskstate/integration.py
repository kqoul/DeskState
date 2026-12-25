"""Per-user shortcuts and opt-in hotkey."""
import ctypes as ct
import sys
from pathlib import Path
import subprocess

from win32com.shell import shell, shellcon
import pythoncom


def shortcut(d=None, enabled=True):
    folder = shellcon.CSIDL_DESKTOPDIRECTORY if d else shellcon.CSIDL_STARTUP
    root = Path(shell.SHGetFolderPath(0, folder, None, 0))
    link = root / (f"DeskState-{d['id'][:10]}.lnk" if d else "DeskState.lnk")
    if not enabled:
        link.unlink(missing_ok=True)
        return
    frozen = getattr(sys, "frozen", False)
    exe = Path(sys.executable) if frozen else Path(sys.executable).with_name("pythonw.exe")
    args = [] if frozen else ["-m", "deskstate"]
    if d:
        args.extend(["--workspace", d["id"]])
    item = pythoncom.CoCreateInstance(shell.CLSID_ShellLink, None, pythoncom.CLSCTX_INPROC_SERVER,
                                      shell.IID_IShellLink)
    item.SetPath(str(exe))
    item.SetArguments(subprocess.list2cmdline(args))
    item.SetWorkingDirectory(str(exe.parent if frozen else Path(__file__).resolve().parents[1]))
    item.SetDescription(d["name"] if d else "DeskState")
    item.QueryInterface(pythoncom.IID_IPersistFile).Save(str(link), 0)
    return link


def hotkey(handle, enabled):
    user = ct.windll.user32
    handle = ct.c_void_p(handle)
    user.UnregisterHotKey(handle, 121)
    if enabled and not user.RegisterHotKey(handle, 121, 0x4003, ord("D")):
        raise RuntimeError("Ctrl+Alt+D is already registered.")
