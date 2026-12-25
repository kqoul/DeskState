import logging
from logging.handlers import RotatingFileHandler
import sys

from deskstate.store import ROOT


def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(handlers=[RotatingFileHandler(ROOT / "deskstate.log", maxBytes=200000,
                                                      backupCount=1)], level=logging.WARNING)
    if len(sys.argv) > 1 and sys.argv[1] != "--workspace":
        from deskstate.cli import main as cli
        return cli(sys.argv[1:])
    import subprocess
    from pathlib import Path
    exe = Path(__file__).resolve().parents[1] / "dist" / "DeskState" / "DeskState.exe"
    if not exe.exists():
        print("Build the WinUI app with build.ps1 or launch DeskState.exe directly.", file=sys.stderr)
        return 1
    subprocess.Popen([str(exe), *sys.argv[1:]])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
