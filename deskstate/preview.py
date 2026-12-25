from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QFileInfo, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QFileIconProvider, QWidget


@lru_cache(128)
def icon(path):
    return QFileIconProvider().icon(QFileInfo(path))


def title(w):
    return Path(w["exe"]).stem


class Preview(QWidget):
    def __init__(self, data, large=False):
        super().__init__()
        self.data = data
        self.setMinimumHeight(290 if large else 156)

    def paintEvent(self, event):
        d = self.data
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#192339"))
        p.drawRoundedRect(self.rect(), 11, 11)
        bounds = [m["bounds"] for m in d["monitors"]]
        left, top = [min(r[i] for r in bounds) for i in range(2)]
        width = max(x+w for x, y, w, h in bounds) - left
        height = max(y+h for x, y, w, h in bounds) - top
        k = min((self.width()-32)/width, (self.height()-26)/height)

        def box(r):
            x, y, w, h = r
            return QRectF((self.width()-width*k)/2+(x-left)*k,
                          (self.height()-height*k)/2+(y-top)*k, w*k, h*k)

        for r in bounds:
            p.setPen(QPen(QColor("#7887A0"), 1))
            p.setBrush(QColor("#28364F"))
            p.drawRoundedRect(box(r).adjusted(1, 1, -1, -1), 4, 4)
        font = p.font()
        font.setPixelSize(11)
        p.setFont(font)
        for i, w in reversed(list(enumerate(d["windows"]))):
            r = box(w["rect"])
            color = QColor(d["color"]).lighter(120 + i % 3 * 28)
            color.setAlpha(165 if w["state"] != "minimized" else 60)
            p.setBrush(color)
            p.setPen(QPen(color.lighter(175), 1))
            p.drawRoundedRect(r, 4, 4)
            p.save()
            p.setClipRect(r)
            p.setPen(Qt.GlobalColor.white)
            if r.width() >= 20:
                if not d["imported"]:
                    icon(w["exe"]).paint(p, int(r.x()+5), int(r.y()+5), 16, 16)
                x = r.x() + (6 if d["imported"] else 25)
                p.fillRect(QRectF(r.x(), r.y(), r.width(), 25), QColor(0, 0, 0, 45))
                p.drawText(int(x), int(r.y()+17), title(w))
                p.drawText(int(r.x()+6), int(r.y()+39), "%d × %d" % tuple(w["rect"][2:]))
            p.restore()
        p.end()
