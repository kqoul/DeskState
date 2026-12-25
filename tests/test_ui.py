import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication

from deskstate import ui
from tests.test_core import sample

app = QApplication.instance() or QApplication([])


class Interface(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        for mock in (patch.object(ui.store, "ROOT", self.root),
                     patch.object(ui, "QSettings", return_value=QSettings(
                         str(self.root / "settings.ini"), QSettings.Format.IniFormat))):
            mock.start()
            self.addCleanup(mock.stop)
        self.window = ui.Main()
        self.addCleanup(self.window.close)

    def test_pages(self):
        ui.store.save(sample(), self.root)
        for name in self.window.tabs:
            self.window.navigate(name)
            self.assertEqual(self.window.heading.text(), name)
        editor = ui.Editor(self.window, sample())
        self.assertEqual(editor.items.count(), 1)
        editor.close()

    def test_render(self):
        from PySide6.QtTest import QTest
        for i, (name, color, glyph) in enumerate([
            ("Development", "#365CD5", "⌘"), ("School", "#038478", "✎"),
            ("Productivity", "#8250C5", "◈"), ("Writing", "#BC5739", "✦")]):
            d = sample()
            d.update(name=name, color=color, icon=glyph)
            rects = [
                [[0,0,1190,1040],[1190,0,730,520],[1190,520,730,520]],
                [[90,80,1000,900],[950,220,870,740]],
                [[0,0,960,1040],[960,0,960,1040]],
                [[380,60,1160,930]]
            ][i]
            paths = [r"C:\Windows\explorer.exe", r"C:\Windows\System32\notepad.exe",
                     r"C:\Windows\System32\cmd.exe"]
            d["windows"] = [dict(d["windows"][0], rect=r, exe=paths[(i+j)%3])
                            for j, r in enumerate(rects)]
            ui.store.save(d, self.root)
        w = self.window
        w.resize(1060, 840)
        w.show()
        for mode in ("Light", "Dark"):
            w.change_theme(mode)
            w.navigate("Overview")
            QTest.qWait(650)
            app.processEvents()
            shot = w.grab()
            self.assertFalse(shot.isNull())
            if os.getenv("DESKSTATE_SHOTS"):
                self.assertTrue(shot.save(f"docs/{mode}.png"))



    def test_edit_and_restore(self):
        from PySide6.QtTest import QTest
        from PySide6.QtCore import Qt
        editor = ui.Editor(self.window, sample())
        editor.name.setText("Renamed")
        editor.append_app(r"C:\Apps\Second.exe")
        editor.items.item(0).setCheckState(Qt.CheckState.Unchecked)
        editor.submit()
        d = ui.store.read(next((self.root / "workspaces").glob("*.json")))
        self.assertEqual(d["name"], "Renamed")
        self.assertEqual(len(d["windows"]), 1)
        self.assertEqual(d["windows"][0]["class"], "*")
        with patch.object(ui, "restore", return_value=[["Second.exe", "Success"]]), patch.object(ui, "alert"):
            self.window.run_restore(d)
            for _ in range(100):
                QTest.qWait(20)
                if not self.window.job:
                    break
            self.assertIsNone(self.window.job)
            self.assertEqual(self.window.history()[0]["name"], "Renamed")
