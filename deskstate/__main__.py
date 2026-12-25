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
    from deskstate.ui import main as gui
    return gui()


if __name__ == "__main__":
    raise SystemExit(main())
