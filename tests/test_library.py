from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from deskstate import cli, library, store
from tests.test_core import sample


class Library(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name)
        mock = patch.object(store, "ROOT", self.base / "data")
        mock.start()
        self.addCleanup(mock.stop)

    def test_export(self):
        d = sample()
        path = self.base / "export.json"
        library.export(d, path)
        with self.assertRaises(FileExistsError):
            library.export(d, path)
        with self.assertRaises(ValueError):
            library.export(d, store.ROOT / "a.json")
        imported = library.load_external(path)
        self.assertNotEqual(imported["id"], d["id"])
        self.assertTrue(library.clone(imported)["imported"])

    def test_ignore_trust_claim(self):
        d = sample()
        path = store.save(d)
        imported = library.load_external(path)
        self.assertTrue(imported["imported"])
        self.assertEqual(cli.lookup("school"), d)
        library.remove(d)
        self.assertEqual(cli.lookup(None), [])

    def test_unsafe_paths(self):
        for path in [r"\\server\share\app.exe", r"C:\..\x.exe", r"C:\Apps\CON.exe",
                     r"C:\Apps\x.exe:stream.exe", r"C:\x.cmd", "app.exe"]:
            d = sample()
            d["windows"][0]["exe"] = path
            with self.assertRaises(ValueError):
                store.validate(d)

    def test_bad_geometry(self):
        d = sample()
        d["windows"][0]["rect"][2] = -1
        with self.assertRaises(ValueError):
            store.validate(d)

    def test_cli_denial(self):
        d = dict(sample(), imported=True)
        store.save(d)
        with patch("builtins.input", return_value="n"), patch.object(cli, "restore") as run:
            self.assertEqual(cli.main(["restore", d["id"]]), 1)
            run.assert_not_called()

    def test_folder_adapter(self):
        from deskstate.adapters import adapter, explorer
        d = sample()
        w = d["windows"][0]
        w.update(folder=r"C:\Windows")
        with self.assertRaises(ValueError):
            store.validate(d)
        w["exe"] = str(explorer())
        store.validate(d)
        self.assertEqual(adapter(w).arguments(w), [str(explorer()), w["folder"]])
        w["folder"] = r"\\server\folder"
        with self.assertRaises(ValueError):
            store.validate(d)
