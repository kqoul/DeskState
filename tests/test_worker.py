from unittest import TestCase
from unittest.mock import Mock, patch
from tempfile import TemporaryDirectory
from pathlib import Path
from deskstate import worker, store
from deskstate.restore import restore
from tests.test_core import sample


class Worker(TestCase):
    def test_contract(self):
        with TemporaryDirectory() as root, patch.object(store, "ROOT", Path(root)):
            doc = worker.handle(dict(op="save", doc=sample()))["doc"]
            self.assertEqual(worker.handle(dict(op="list"))["docs"], [doc])
            stale = doc.copy()
            worker.handle(dict(op="save", doc=doc))
            with self.assertRaises(ValueError):
                worker.handle(dict(op="save", doc=stale))
            worker.handle(dict(op="delete", doc=doc))
            self.assertEqual(worker.handle(dict(op="list"))["docs"], [])

    def test_cancel(self):
        backend = Mock()
        result = restore(sample(), backend, cancelled=lambda: True)
        self.assertIn("cancelled", result[0][1])
        backend.place.assert_not_called()
        backend.launch.assert_not_called()

    def test_capture_titles_are_ephemeral(self):
        d = sample()
        with patch.object(worker.native, "scan", return_value={1: d["windows"][0]}), \
             patch.object(worker.native.gui, "GetWindowText", return_value="Private title"):
            draft = worker.capture()
            self.assertEqual(draft["titles"], ["Private title"])
            self.assertNotIn("Private title", str(draft["doc"]))
