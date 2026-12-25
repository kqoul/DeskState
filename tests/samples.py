"""Generate synthetic data for the measurement script in its temporary folder."""
from deskstate import store
from tests.test_core import sample


def generate():
    paths = [r"C:\Windows\explorer.exe", r"C:\Windows\System32\notepad.exe",
             r"C:\Windows\System32\cmd.exe"]
    for name, rectangles in [
        ("Study", [[0, 0, 960, 1040], [960, 0, 960, 1040]]),
        ("Writing", [[240, 80, 1440, 890]]),
        ("Development", [[0, 0, 1160, 1040], [1160, 0, 760, 520], [1160, 520, 760, 520]])
    ]:
        d = sample()
        d["name"] = name
        d["windows"] = [dict(d["windows"][0], rect=r, exe=p) for r, p in zip(rectangles, paths)]
        store.save(d)


if __name__ == "__main__":
    generate()
