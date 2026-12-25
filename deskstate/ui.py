import json
import sys
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal, QTimer, QSettings, QPropertyAnimation
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QPushButton, QVBoxLayout, QHBoxLayout, QGridLayout,
    QWidget, QLabel, QFrame, QScrollArea, QMessageBox, QDialog, QLineEdit,
    QListWidget, QListWidgetItem, QComboBox, QProgressBar, QGraphicsOpacityEffect
)

from . import native, store
from .restore import restore
from .preview import Preview, title, icon


def button(text, action, style=""):
    b = QPushButton(text)
    b.setObjectName(style)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    b.clicked.connect(lambda: action())
    return b


def label(text, style=""):
    widget = QLabel(text)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    widget.setObjectName(style)
    return widget


def row(parent, *items):
    layout = QHBoxLayout()
    for item in items:
        if item is None:
            layout.addStretch()
        else:
            layout.addWidget(item)
    parent.addLayout(layout)
    return layout


def alert(parent, message):
    box = QMessageBox(parent)
    box.setWindowTitle("DeskState")
    box.setTextFormat(Qt.TextFormat.PlainText)
    box.setText(str(message))
    box.exec()


class Job(QThread):
    done = Signal(object)
    progress = Signal(int, str)

    def run(self):
        try:
            result = self.task(self.progress.emit)
        except Exception as exc:
            result = exc
        self.done.emit(result)


class Editor(QDialog):
    def __init__(self, parent, d):
        super().__init__(parent)
        self.d = d
        self.setWindowTitle("Workspace details")
        self.resize(720, 670)
        self.layout_box = v = QVBoxLayout(self)
        self.name = QLineEdit(d["name"])
        self.name.setMaxLength(100)
        self.name.setPlaceholderText("Development, Gaming, School or Productivity")
        row(v, label("Workspace", "heading"), self.name)
        self.preview = Preview(d, True)
        v.addWidget(self.preview)
        v.addWidget(label("Include windows", "heading"))
        self.items = QListWidget()
        for w in d["windows"]:
            item = QListWidgetItem(f'{title(w)}   ·   {w["state"]}   ·   {w["rect"][2]} × {w["rect"][3]}     {w["exe"]}')
            item.setCheckState(Qt.CheckState.Checked)
            item.setToolTip(w["exe"])
            if not d["imported"]:
                item.setIcon(icon(w["exe"]))
            self.items.addItem(item)
        v.addWidget(self.items)
        row(v, None, button("Cancel", self.reject), button("Save workspace", self.submit, "primary"))

    def submit(self):
        d = dict(self.d, name=self.name.text().strip(), modified=store.now())
        d["windows"] = [w for i, w in enumerate(d["windows"])
                        if self.items.item(i).checkState() == Qt.CheckState.Checked]
        if not d["name"] or not d["windows"]:
            return alert(self, "Enter a name and select at least one window.")
        try:
            store.save(d)
            self.accept()
        except Exception as exc:
            alert(self, exc)


class Main(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("DeskState")
        self.resize(1120, 760)
        self.setMinimumSize(800, 550)
        self.settings = QSettings("DeskState", "DeskState")
        self.job = None
        self.page = "Overview"
        self.cols = 0
        root = QWidget()
        self.setCentralWidget(root)
        outer = QHBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        side = QFrame()
        side.setObjectName("side")
        side.setFixedWidth(188)
        outer.addWidget(side)
        nav = QVBoxLayout(side)
        nav.setContentsMargins(14, 28, 14, 20)
        nav.addWidget(label("  ◩  DeskState", "brand"))
        nav.addSpacing(34)
        self.tabs = {}
        for name, glyph in zip(("Overview", "Workspaces", "Activity", "Settings"), "◫▤◷⚙"):
            tab = button(glyph + "    " + name, lambda n=name: self.navigate(n), "tab")
            tab.setCheckable(True)
            self.tabs[name] = tab
            nav.addWidget(tab)
        nav.addStretch()
        nav.addWidget(label("  Local storage  ·  v0.1.0", "muted"))
        body = QVBoxLayout()
        body.setContentsMargins(24, 26, 24, 16)
        outer.addLayout(body, 1)
        self.heading = label("", "title")
        self.capture_button = button("＋  Capture Current Desktop", self.capture, "primary")
        row(body, self.heading, None, self.capture_button)
        body.addSpacing(12)
        self.area = QScrollArea()
        self.area.setWidgetResizable(True)
        body.addWidget(self.area)
        self.progress = QProgressBar()
        self.progress.hide()
        body.addWidget(self.progress)
        self.refresh_timer = QTimer(self, singleShot=True, interval=120)
        self.refresh_timer.timeout.connect(self.refresh)
        QApplication.styleHints().colorSchemeChanged.connect(self.theme)
        self.theme()
        self.navigate("Overview")

    def theme(self, *_):
        mode = self.settings.value("theme", "System")
        dark = mode == "Dark" or (mode == "System" and
                                  QApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark)
        bg, panel, text, muted, edge, hover = (
            ("#12151B", "#1B2029", "#F1F4FC", "#ADB8CB", "#303746", "#2B3547") if dark else
            ("#F5F7FB", "#FFFFFF", "#172035", "#586781", "#E0E5ED", "#E9EFFB"))
        self.setStyleSheet(f"""
        QWidget {{color:{text}; background:{bg}; font: 10pt 'Segoe UI';}}
        QFrame#side,QFrame#card,QListWidget,QLineEdit,QComboBox {{background:{panel};border:1px solid {edge};}}
        QFrame#card {{border-radius:16px;}}
        QScrollArea {{border:none;}}
        QLabel {{background:transparent;}}
        QLabel#title {{font: 700 20pt 'Segoe UI';}}
        QLabel#brand {{font: 700 15pt 'Segoe UI';}}
        QLabel#heading {{font: 600 12pt 'Segoe UI';}}
        QLabel#muted {{color:{muted};font-size:9pt;}}
        QPushButton,QLineEdit,QComboBox {{padding:9px 12px;border-radius:8px;}}
        QPushButton {{background:{hover};border:none;font-weight:600;}}
        QPushButton#tab {{text-align:left;background:transparent;padding:12px;}}
        QPushButton:hover,QPushButton#tab:checked,QPushButton#tab:hover {{background:{edge};}}
        QPushButton#primary {{background:#315FD4;color:white;}}
        QPushButton#primary:hover {{background:#244AB1;}}
        QListWidget::item {{padding:6px;}}
        """)

    def navigate(self, name):
        self.page = name
        for key, tab in self.tabs.items():
            tab.setChecked(name == key)
        self.refresh()
        if hasattr(self, "fade") and self.area.graphicsEffect():
            self.fade.stop()
        effect = QGraphicsOpacityEffect(self.area)
        self.area.setGraphicsEffect(effect)
        self.fade = QPropertyAnimation(effect, b"opacity", self)
        self.fade.setDuration(140)
        self.fade.setStartValue(0.45)
        self.fade.setEndValue(1.)
        self.fade.finished.connect(lambda: self.area.setGraphicsEffect(None))
        self.fade.start(QPropertyAnimation.DeletionPolicy.DeleteWhenStopped)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "refresh_timer") and self.cols != self.columns():
            self.refresh_timer.start()

    def columns(self):
        return max(1, (self.width()-240)//320)

    def refresh(self):
        self.cols = self.columns()
        self.heading.setText(self.page)
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 6, 12, 10)
        layout.setSpacing(16)
        self.area.setWidget(content)
        if self.page == "Settings":
            choices = QComboBox()
            choices.addItems(["System", "Light", "Dark"])
            choices.setCurrentText(self.settings.value("theme", "System"))
            choices.currentTextChanged.connect(self.change_theme)
            row(layout, label("Appearance", "heading"), None, choices)
        elif self.page == "Activity":
            for entry in self.history():
                layout.addWidget(label(entry["date"][:16].replace("T"," ") + "    " + entry["name"], "heading"))
                for path, result in entry["rows"]:
                    layout.addWidget(label(Path(path).stem + "    " + result))
            if not self.history():
                layout.addWidget(label("Restore a workspace to see its results here."))
        else:
            docs = []
            for path in (store.ROOT / "workspaces").glob("*.json"):
                try:
                    docs.append(store.read(path))
                except Exception:
                    layout.addWidget(label("Could not load " + path.name + " · Check the backup."))
            docs.sort(key=lambda d: d["modified"], reverse=True)
            if self.page == "Overview":
                recent = list(dict.fromkeys(e["id"] for e in self.history()))
                by_id = {d["id"]: d for d in docs}
                latest = [by_id[k] for k in recent if k in by_id][:self.cols]
                if latest:
                    layout.addWidget(label("Recently restored", "heading"))
                    row(layout, *[button(d["name"], lambda item=d: self.run_restore(item)) for d in latest], None)
            layout.addWidget(label(f"Saved workspaces   {len(docs)}", "heading"))
            if not docs:
                layout.addSpacing(80)
                for text, style in [("Make this layout yours", "title"),
                                    ("Capture your open windows, then choose which ones to keep.", "muted"),
                                    ("Development    ·    Gaming    ·    School    ·    Productivity", "")]:
                    item = label(text, style)
                    item.setAlignment(Qt.AlignmentFlag.AlignCenter)
                    layout.addWidget(item)
            grid = QGridLayout()
            grid.setSpacing(15)
            layout.addLayout(grid)
            for col in range(self.cols):
                grid.setColumnStretch(col, 1)
            for i, d in enumerate(docs):
                grid.addWidget(self.card(d), *divmod(i, self.cols))
        layout.addStretch()

    def card(self, d):
        frame = QFrame()
        frame.setObjectName("card")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)
        layout.addWidget(Preview(d))
        name = label(d["icon"] + "  " + d["name"], "heading")
        name.setToolTip(d["name"])
        name.setMinimumWidth(1)
        layout.addWidget(name)
        count = len({w["exe"].lower() for w in d["windows"]})
        date = datetime.fromisoformat(d["modified"]).astimezone().strftime("%b %d, %Y")
        layout.addWidget(label(f"{count} app{'' if count == 1 else 's'}  ·  {len(d['windows'])} window{'' if len(d['windows']) == 1 else 's'}  ·  {date}", "muted"))
        row(layout, button("Inspect", lambda: self.edit(d)), None,
            button("Restore", lambda: self.run_restore(d), "primary"))
        return frame

    def change_theme(self, value):
        self.settings.setValue("theme", value)
        self.theme()

    def history(self):
        return json.loads(self.settings.value("history", "[]"))

    def start(self, task, callback, total=0):
        if self.job:
            return
        self.centralWidget().setEnabled(False)
        self.progress.setRange(0, total)
        self.progress.setValue(0)
        self.progress.show()
        self.job = Job(self)
        self.job.task = task
        self.job.progress.connect(self.update_progress)
        self.callback = callback
        self.job.done.connect(self.finish)
        self.job.start()

    def update_progress(self, value, text):
        self.progress.setValue(value)
        self.progress.setFormat("%v / %m   " + Path(text).name)

    def finish(self, result):
        self.job.wait()
        self.job.deleteLater()
        self.job = None
        self.centralWidget().setEnabled(True)
        self.progress.hide()
        if isinstance(result, Exception):
            return alert(self, result)
        self.callback(result)

    def capture(self):
        self.start(lambda _: native.capture(""), self.edit)

    def edit(self, d):
        if not d["windows"]:
            return alert(self, "No manageable windows found. Open an application and try again.")
        if Editor(self, d).exec():
            self.navigate("Overview")

    def run_restore(self, d):
        def summary(rows):
            entry = dict(id=d["id"], name=d["name"], date=datetime.now().isoformat(), rows=rows)
            self.settings.setValue("history", json.dumps([entry] + self.history()[:49]))
            self.refresh()
            alert(self, "\n".join(Path(p).stem + "    " + s for p, s in rows))
        self.start(lambda progress: restore(d, native, progress=progress), summary, len(d["windows"]))

    def closeEvent(self, event):
        if self.job:
            event.ignore()


def main():
    native.dpi()
    app = QApplication(sys.argv)
    window = Main()
    window.show()
    return app.exec()

