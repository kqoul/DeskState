"""Only typed options are consumed. No free-form argument strings."""
from pathlib import Path

import win32api
import win32file


def explorer():
    return Path(win32api.GetWindowsDirectory()) / "explorer.exe"


class Application:
    def arguments(self, w):
        return [w["exe"]]

    def accepts(self, handle, w):
        return True


class ExplorerFolder(Application):
    def arguments(self, w):
        folder = Path(w["folder"])
        if not folder.is_dir() or win32file.GetDriveType(folder.anchor) != 3:
            raise ValueError("Choose an existing directory on a fixed local drive")
        return [str(explorer()), str(folder)]

    def accepts(self, handle, w):
        import pythoncom
        from win32com.client import Dispatch
        pythoncom.CoInitialize()
        try:
            for window in Dispatch("Shell.Application").Windows():
                try:
                    if int(window.HWND) == handle:
                        return Path(window.Document.Folder.Self.Path) == Path(w["folder"])
                except Exception:
                    continue
            return False
        finally:
            pythoncom.CoUninitialize()


def adapter(w):
    if "folder" in w:
        if Path(w["exe"]) != explorer():
            raise ValueError("Folder options require Windows Explorer")
        return ExplorerFolder()
    return Application()
