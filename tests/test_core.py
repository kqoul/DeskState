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

    def test_import_gate(self):
        d = sample()
        d["imported"] = True
        with self.assertRaises(PermissionError):
            restore(d, Mock())

    def test_disconnected(self):
        from deskstate.restore import target
        d = sample()
        self.assertEqual(target(d["windows"][0], d["monitors"],
                                [dict(device="B", work=[-960, 0, 960, 520])]),
                         [-955, 10, 320, 240])

    def test_continue_and_skip(self):
        d = sample()
        w = d["windows"][0]
        other = dict(w, exe=r"C:\Apps\Other.exe")
        d["windows"] = [w, w, other, other]
        backend = Mock()
        backend.displays.return_value = d["monitors"]
        backend.scan.return_value = {1: other, 2: other}
        backend.launch.side_effect = FileNotFoundError()
        rows = restore(d, backend)
        self.assertEqual([s.split()[0] for _, s in rows],
                         ["Failed", "Skipped", "Success", "Success"])
        self.assertEqual([call.args[0] for call in backend.place.call_args_list], [1, 2])

    def test_delayed_launch(self):
        d = sample()
        backend = Mock()
        backend.displays.return_value = d["monitors"]
        backend.scan.side_effect = [{}, {}, {3: d["windows"][0]}]
        self.assertIn("Launched", restore(d, backend)[0][1])
