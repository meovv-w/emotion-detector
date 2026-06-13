"""
Overlay UI — PyQt5 transparent overlay system.
Region selector + Analysis panel with subtitles.
"""

import sys
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QVBoxLayout, QHBoxLayout,
    QPushButton, QFrame, QScrollArea, QSizePolicy, QComboBox,
)
from PyQt5.QtCore import (
    Qt, QTimer, pyqtSignal, QPoint, QRect, QSize,
)
from PyQt5.QtGui import (
    QPainter, QColor, QPen, QBrush, QFont, QPixmap,
    QLinearGradient, QImage, QFontMetrics,
)
import config

from subtitle_line import SubtitleLine


# ============================================================
#  Region Selector
# ============================================================
class RegionSelector(QWidget):
    region_selected = pyqtSignal(int, int, int, int)

    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowState(Qt.WindowFullScreen)
        self.setCursor(Qt.CrossCursor)
        self._start = QPoint()
        self._end = QPoint()
        self._selecting = False
        self._geo = QApplication.primaryScreen().geometry()
        self.setGeometry(self._geo)
        self.hide()

    def start_selection(self):
        self._start = QPoint()
        self._end = QPoint()
        self._selecting = False
        self.showFullScreen()
        self.raise_()
        self.activateWindow()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor(0, 0, 0, 100))
        if not self._start.isNull() and not self._end.isNull():
            r = QRect(self._start, self._end).normalized()
            p.setCompositionMode(QPainter.CompositionMode_Clear)
            p.fillRect(r, Qt.transparent)
            p.setCompositionMode(QPainter.CompositionMode_SourceOver)
            p.setPen(QPen(QColor(0, 180, 255), 2))
            p.drawRect(r)
            p.setBrush(QColor(0, 180, 255))
            p.setPen(Qt.NoPen)
            for c in [r.topLeft(), r.topRight(), r.bottomLeft(), r.bottomRight()]:
                p.drawEllipse(c, 6, 6)
            sz = f"{r.width()} x {r.height()}"
            p.setFont(QFont("Segoe UI", 12))
            fm = QFontMetrics(p.font())
            tw = fm.horizontalAdvance(sz)
            bg = QRect((r.width()-tw)//2+r.x(), r.y()-36, tw+20, 28)
            p.setBrush(QColor(0, 0, 0, 200))
            p.setPen(Qt.NoPen)
            p.drawRoundedRect(bg, 6, 6)
            p.setPen(QColor(255, 255, 255))
            p.drawText(bg, Qt.AlignCenter, sz)
        if not self._selecting:
            txt = "Drag to select detection area  |  ESC to cancel"
            p.setFont(QFont("Segoe UI", 14))
            fm = QFontMetrics(p.font())
            tw = fm.horizontalAdvance(txt)
            bg = QRect((self.width()-tw)//2, 50, tw+40, 40)
            p.setBrush(QColor(0, 0, 0, 220))
            p.setPen(Qt.NoPen)
            p.drawRoundedRect(bg, 10, 10)
            p.setPen(QColor(0, 200, 255))
            p.drawText(bg, Qt.AlignCenter, txt)
        p.end()

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._start = self._end = e.pos()
            self._selecting = True
            self.update()

    def mouseMoveEvent(self, e):
        if self._selecting:
            self._end = e.pos()
            self.update()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self._selecting:
            self._end = e.pos()
            self._selecting = False
            r = QRect(self._start, self._end).normalized()
            if r.width() > 50 and r.height() > 50:
                self.hide()
                g = self._geo
                self.region_selected.emit(g.x()+r.x(), g.y()+r.y(), r.width(), r.height())

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.hide()


# ============================================================
#  Emotion Bar (animated)
# ============================================================
class EmotionBar(QWidget):
    def __init__(self, name, color, parent=None):
        super().__init__(parent)
        self._name = name
        self._color = QColor(color)
        self._value = 0.0
        self._target = 0.0
        self.setFixedHeight(26)
        self._timer = QTimer(self, timeout=self._tick)
        self._timer.start(30)

    def set_value(self, v):
        self._target = max(0.0, min(1.0, v))

    def _tick(self):
        old = self._value
        self._value += (self._target - self._value) * 0.25
        if abs(self._value - self._target) > 0.001:
            self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        p.setBrush(QColor(30, 30, 45))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(0, 0, w, h, 5, 5)
        bw = int(w * self._value)
        if bw > 2:
            g = QLinearGradient(0, 0, bw, 0)
            c = self._color
            g.setColorAt(0, QColor(c.red(), c.green(), c.blue(), 220))
            g.setColorAt(1, QColor(c.red(), c.green(), c.blue(), 140))
            p.setBrush(QBrush(g))
            p.drawRoundedRect(0, 0, bw, h, 5, 5)
        p.setPen(QColor(200, 200, 210))
        p.setFont(QFont("Segoe UI", 10))
        p.drawText(8, 0, w-70, h, Qt.AlignVCenter|Qt.AlignLeft, self._name)
        p.setPen(QColor(160, 160, 170))
        p.drawText(w-60, 0, 52, h, Qt.AlignVCenter|Qt.AlignRight, f"{self._value*100:.0f}%")
        p.end()


# ============================================================
#  Credibility Gauge
# ============================================================
class CredGauge(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._score = 0.5
        self._label = "Waiting"
        self.setFixedSize(90, 90)

    def set_score(self, s, label=""):
        self._score = max(0.0, min(1.0, s))
        self._label = label
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        cx, cy = w//2, h//2
        r = min(w,h)//2 - 8
        p.setPen(QPen(QColor(50, 50, 65), 5))
        p.setBrush(QColor(25, 25, 38))
        p.drawEllipse(cx-r, cy-r, r*2, r*2)
        color = QColor(46,204,113) if self._score >= 0.7 else QColor(241,196,15) if self._score >= 0.5 else QColor(231,76,60)
        p.setPen(QPen(color, 5, Qt.SolidLine, Qt.RoundCap))
        p.drawArc(cx-r, cy-r, r*2, r*2, 90*16, -int(self._score*360*16))
        p.setPen(QColor(240, 240, 240))
        p.setFont(QFont("Segoe UI", 16, QFont.Bold))
        p.drawText(0, cy-14, w, 24, Qt.AlignCenter, f"{self._score*100:.0f}")
        p.setFont(QFont("Segoe UI", 9))
        p.setPen(QColor(160, 160, 170))
        p.drawText(0, cy+6, w, 16, Qt.AlignCenter, self._label)
        p.end()


# ============================================================
#  Subtitle Line (word-by-word animation)
# ============================================================
#  Analysis Panel
# ============================================================
class AnalysisPanel(QWidget):
    closed = pyqtSignal()
    reselect = pyqtSignal()
    language_changed = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self._emotion_bars = {}
        self._subtitle_lines = []
        self._drag_pos = None
        self._setup_ui()
        # Start off-screen to prevent flash
        self.move(-10000, -10000)

    def _setup_ui(self):
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedWidth(420)
        self.setMinimumHeight(600)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Header
        header = QFrame()
        header.setFixedHeight(38)
        header.setStyleSheet("""
            QFrame { background: #0d1117; border-top-left-radius: 14px; border-top-right-radius: 14px; }
        """)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(14, 0, 10, 0)
        title = QLabel("Emotion Analyzer")
        title.setStyleSheet("color: #58a6ff; font-size: 13px; font-weight: bold; font-family: 'Segoe UI';")
        hl.addWidget(title)
        hl.addStretch()

        self._reselect_btn = QPushButton("\u21bb Re-select")
        self._reselect_btn.setStyleSheet("""
            QPushButton { color: #8b949e; background: #161b22; border: 1px solid #30363d;
                border-radius: 8px; font-size: 11px; padding: 3px 10px; font-family: 'Segoe UI'; }
            QPushButton:hover { color: #58a6ff; border-color: #58a6ff; }
        """)
        self._reselect_btn.clicked.connect(self.reselect.emit)
        hl.addWidget(self._reselect_btn)

        # Language selector
        self._lang_combo = QComboBox()
        self._lang_combo.addItems(["ZH 中文", "EN English", "JA 日本語", "KO 한국어", "Auto"])
        self._lang_combo.setStyleSheet("""
            QComboBox { color: #8b949e; background: #161b22; border: 1px solid #30363d;
                border-radius: 6px; padding: 2px 8px; font-size: 10px; font-family: 'Segoe UI'; }
            QComboBox:hover { border-color: #58a6ff; }
            QComboBox QAbstractItemView { background: #161b22; color: #e6edf3; selection-background-color: #21262d; }
        """)
        self._lang_combo.currentTextChanged.connect(self._on_lang_change)
        hl.addWidget(self._lang_combo)

        close = QPushButton("\u2715")
        close.setFixedSize(26, 26)
        close.setStyleSheet("""
            QPushButton { color: #8b949e; background: transparent; border: none;
                font-size: 14px; border-radius: 13px; }
            QPushButton:hover { background: #da3633; color: white; }
        """)
        close.clicked.connect(self._close)
        hl.addWidget(close)
        root.addWidget(header)

        # Content area (scrollable if needed)
        content = QFrame()
        content.setStyleSheet("""
            QFrame { background: #0d1117; border-bottom-left-radius: 14px; border-bottom-right-radius: 14px; }
        """)
        cl = QVBoxLayout(content)
        cl.setContentsMargins(14, 10, 14, 10)
        cl.setSpacing(6)

        # Face row
        top = QHBoxLayout()
        top.setSpacing(12)
        self._face = QLabel("\U0001f464")
        self._face.setFixedSize(68, 68)
        self._face.setStyleSheet("background: #161b22; border: 2px solid #30363d; border-radius: 10px; font-size: 26px;")
        self._face.setAlignment(Qt.AlignCenter)
        top.addWidget(self._face)
        info = QVBoxLayout()
        info.setSpacing(3)
        self._emo_label = QLabel("neutral")
        self._emo_label.setStyleSheet("color: #e6edf3; font-size: 15px; font-weight: bold; font-family: 'Segoe UI';")
        info.addWidget(self._emo_label)
        self._status = QLabel("Waiting...")
        self._status.setStyleSheet("color: #8b949e; font-size: 11px; font-family: 'Segoe UI';")
        info.addWidget(self._status)
        self._fps_label = QLabel("FPS: --")
        self._fps_label.setStyleSheet("color: #484f58; font-size: 10px; font-family: 'Segoe UI';")
        info.addWidget(self._fps_label)
        top.addLayout(info)
        top.addStretch()
        self._gauge = CredGauge()
        top.addWidget(self._gauge)
        cl.addLayout(top)

        cl.addWidget(self._sep())

        # Emotion bars
        bl = QLabel("EMOTIONS")
        bl.setStyleSheet("color: #484f58; font-size: 9px; font-weight: bold; letter-spacing: 1px; font-family: 'Segoe UI';")
        cl.addWidget(bl)
        for name, color in config.EMOTION_COLORS.items():
            bar = EmotionBar(name, color)
            self._emotion_bars[name] = bar
            cl.addWidget(bar)

        cl.addWidget(self._sep())

        # Analysis text
        self._analysis = QLabel("")
        self._analysis.setStyleSheet("color: #d29922; font-size: 11px; font-family: 'Segoe UI';")
        self._analysis.setWordWrap(True)
        self._analysis.setMinimumHeight(20)
        cl.addWidget(self._analysis)

        cl.addWidget(self._sep())

        # Subtitles
        sl = QLabel("SUBTITLES")
        sl.setStyleSheet("color: #484f58; font-size: 9px; font-weight: bold; letter-spacing: 1px; font-family: 'Segoe UI';")
        cl.addWidget(sl)

        # Subtitle scroll area
        self._sub_scroll = QScrollArea()
        self._sub_scroll.setWidgetResizable(True)
        self._sub_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._sub_scroll.setMaximumHeight(200)
        self._sub_scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        self._sub_container = QWidget()
        self._sub_container.setStyleSheet("background: transparent;")
        self._sub_box = QVBoxLayout(self._sub_container)
        self._sub_box.setContentsMargins(0, 0, 0, 0)
        self._sub_box.setSpacing(4)
        self._sub_scroll.setWidget(self._sub_container)
        cl.addWidget(self._sub_scroll)

        root.addWidget(content)

        # Shadow
        from PyQt5.QtWidgets import QGraphicsDropShadowEffect
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(24)
        shadow.setColor(QColor(0, 0, 0, 120))
        shadow.setOffset(0, 4)
        self.setGraphicsEffect(shadow)

    def _sep(self):
        s = QFrame()
        s.setFrameShape(QFrame.HLine)
        s.setStyleSheet("background: #21262d; max-height: 1px;")
        return s

    def _close(self):
        self.hide()
        self.closed.emit()

    def _on_lang_change(self, text):
        lang_map = {"ZH 中文": "zh", "EN English": "en", "JA 日本語": "ja", "KO 한국어": "ko", "Auto": None}
        lang = lang_map.get(text)
        self.language_changed.emit(lang or "")

    def update_emotions(self, emotions, dominant="neutral"):
        emoji = {"happy":"\U0001f60a","sad":"\U0001f622","angry":"\U0001f620","fear":"\U0001f628","surprise":"\U0001f62e","disgust":"\U0001f922","neutral":"\U0001f610"}.get(dominant,"\U0001f610")
        self._emo_label.setText(f"{emoji}  {dominant}")
        for name, bar in self._emotion_bars.items():
            bar.set_value(emotions.get(name, 0.0))

    def update_credibility(self, score, label, analysis=""):
        self._gauge.set_score(score, label)
        if analysis:
            self._analysis.setText(analysis)

    def update_face(self, face_img):
        if face_img is None:
            self._face.setText("\U0001f464")
            return
        import cv2
        rgb = cv2.cvtColor(face_img, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        qimg = QImage(rgb.data, w, h, ch*w, QImage.Format_RGB888)
        pix = QPixmap.fromImage(qimg).scaled(64, 64, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self._face.setPixmap(pix)

    def add_subtitle(self, text, emotion="neutral", cred=0.5):
        """Add a new subtitle line."""
        if len(self._subtitle_lines) >= 5:
            old = self._subtitle_lines.pop(0)
            self._sub_box.removeWidget(old)
            old.setParent(None)
            old.deleteLater()
        line = SubtitleLine()
        line.set_text(text, untrustworthy=False)
        self._subtitle_lines.append(line)
        self._sub_box.addWidget(line)
        sb = self._sub_scroll.verticalScrollBar()
        sb.setValue(sb.maximum())

    def update_last_subtitle(self, text, cred=0.5):
        """Update the last subtitle line with new text (for partial results)."""
        if self._subtitle_lines:
            last = self._subtitle_lines[-1]
            last.set_text(text, untrustworthy=(cred < 0.45))
        else:
            self.add_subtitle(text, cred)
        sb = self._sub_scroll.verticalScrollBar()
        sb.setValue(sb.maximum())

    def update_fps(self, fps):
        self._fps_label.setText(f"FPS: {fps:.1f}")

    def update_status(self, text):
        self._status.setText(text)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._drag_pos = e.globalPos() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, e):
        if self._drag_pos and e.buttons() & Qt.LeftButton:
            self.move(e.globalPos() - self._drag_pos)

    def mouseReleaseEvent(self, e):
        self._drag_pos = None

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(QColor(13, 17, 23, 240))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(self.rect(), 14, 14)
        p.end()
