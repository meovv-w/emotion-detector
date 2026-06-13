"""
Subtitle Line — Clean, minimal.
Shows text. Red if untrustworthy. Nothing else.
"""

from PyQt5.QtWidgets import QWidget, QLabel, QVBoxLayout, QSizePolicy
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QPainter, QColor, QFont, QFontMetrics


class SubtitleLine(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._words = []
        self._shown = 0
        self._untrustworthy = False
        self._timer = QTimer(self, timeout=self._next)
        self.setMinimumHeight(32)
        self.setMaximumHeight(32)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def set_text(self, text, untrustworthy=False):
        self._words = text.split()
        self._shown = 0
        self._untrustworthy = untrustworthy
        if self._words:
            self._timer.start(120)
        self.show()
        self.update()

    def _next(self):
        if self._shown < len(self._words):
            self._shown += 1
            self.update()
        else:
            self._timer.stop()

    def paintEvent(self, e):
        if not self._words:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()

        # BG
        p.setBrush(QColor(18, 18, 30, 200))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(0, 0, w, h, 6, 6)

        # Left bar: red if untrustworthy, green if normal
        bar_color = QColor(231, 76, 60) if self._untrustworthy else QColor(46, 204, 113)
        p.setBrush(bar_color)
        p.drawRoundedRect(0, 2, 3, h-4, 2, 2)

        # Text color
        if self._untrustworthy:
            text_color = QColor(231, 76, 60)  # Red
            current_color = QColor(255, 100, 100)
        else:
            text_color = QColor(210, 210, 220)
            current_color = QColor(0, 200, 255)

        x, y = 10, 4
        p.setFont(QFont("Segoe UI", 12))
        fm = QFontMetrics(p.font())
        max_w = w - 16

        for i, word in enumerate(self._words):
            if i >= self._shown:
                break
            p.setPen(current_color if i == self._shown-1 else text_color)
            tw = fm.horizontalAdvance(word + " ")
            if x + tw > max_w:
                x, y = 10, y + 18
            p.drawText(x, y, tw, 18, Qt.AlignVCenter, word + " ")
            x += tw

        # Cursor
        if self._shown < len(self._words):
            p.setPen(current_color)
            p.drawText(x, y, 10, 18, Qt.AlignVCenter, "|")
        p.end()
