import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

from deskstate.store import read, save, workspace
from deskstate.restore import restore


def sample():
    m = dict(device="A", bounds=[0, 0, 1920, 1080], work=[0, 0, 1920, 1040], primary=True)
    w = {"exe": r"C:\Apps\Editor.exe", "class": "Editor", "rect": [10, 20, 640, 480],
         "state": "normal", "device": "A"}
    return workspace("School", [m], [w])


class Core(unittest.TestCase):
    def test_backup(self):
        with TemporaryDirectory() as folder:
            d = sample()
            p = save(d, Path(folder))
            d["name"] = "Updated"
            save(d, Path(folder))
            self.assertEqual(read(p), d)
            self.assertEqual(read(p.with_suffix(".bak"))["name"], "School")

    def test_no_arguments(self):
        d = sample()
        d["windows"][0]["arguments"] = "bad"
        with self.assertRaises(ValueError):
            restore(d, Mock())

    def test_reuse(self):
        d = sample()
        backend = Mock()
        backend.scan.return_value = {42: d["windows"][0]}
        backend.displays.return_value = d["monitors"]
        restore(d, backend)
        backend.place.assert_called_once()
        backend.launch.assert_not_called()
