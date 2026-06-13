"""
Main Application — Real-Time Emotion & Credibility Analyzer
"""
import sys, time

if sys.platform == "win32":
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        pass

from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QObject, QThread
import config
from screencap import ScreenCapture
from face_detect import FaceDetector
from emotion import EmotionAnalyzer
from audio import AudioTranscriber
from subtitle_manager import SubtitleManager
from credibility import CredibilityAnalyzer
from overlay import RegionSelector, AnalysisPanel
from hotkeys import HotkeyManager


class AnalysisWorker(QThread):
    result_ready = pyqtSignal(dict)

    def __init__(self, capture, detector, emotion_analyzer):
        super().__init__()
        self._cap = capture
        self._det = detector
        self._emo = emotion_analyzer
        self._running = False
        self._count = 0

    def run(self):
        self._running = True
        while self._running:
            frame = self._cap.latest_frame
            if frame is None:
                time.sleep(0.05)
                continue
            self._count += 1
            do_emo = (self._count % config.ANALYSIS_EVERY_N == 0)
            try:
                faces = self._det.detect(frame)
                r = {"faces": faces, "count": self._count, "ts": time.time()}
                if faces and do_emo:
                    emo = self._emo.analyze(faces[0]["face_img"], 0)
                    if emo:
                        r["emotion"] = emo
                        r["trend"] = self._emo.get_trend(0)
                self.result_ready.emit(r)
            except Exception as e:
                print(f"[Worker] Error: {e}")
            time.sleep(1.0 / config.CAPTURE_FPS)

    def stop(self):
        self._running = False
        self.wait(2000)


class App(QObject):
    def __init__(self):
        super().__init__()
        self._app = QApplication.instance() or QApplication(sys.argv)
        self._app.setQuitOnLastWindowClosed(False)
        self._region = None
        self._last_ui = 0
        self._last_face = None
        self._last_emo = None
        self._last_cred = None
        self._capture = None
        self._worker = None
        self._detector = None
        self._emotion = None
        self._audio = None
        self._subtitle_mgr = None
        self._credibility = None
        self._hotkeys = None
        self._selector = RegionSelector()
        self._panel = AnalysisPanel()
        self._init()

    def _init(self):
        print("=" * 50)
        print("  Emotion & Credibility Analyzer")
        print("=" * 50)

        print("[1/4] Face detector...")
        self._detector = FaceDetector()
        self._detector.load()

        print("[2/4] Emotion analyzer...")
        self._emotion = EmotionAnalyzer()
        self._emotion.load()

        print("[3/4] Credibility engine...")
        self._credibility = CredibilityAnalyzer()

        print("[4/4] Audio transcriber...")
        self._audio = AudioTranscriber()
        self._audio.load()

        self._subtitle_mgr = SubtitleManager(self._audio)

        print("\nReady!")

        # Connect signals
        self._selector.region_selected.connect(self._on_region)
        self._panel.closed.connect(self._quit)
        self._panel.reselect.connect(lambda: self._selector.start_selection())
        self._panel.language_changed.connect(self._on_lang_change)

        # Subtitle poll timer
        self._sub_timer = QTimer()
        self._sub_timer.timeout.connect(self._poll_subtitles)
        self._sub_timer.start(200)

    def _on_region(self, left, top, w, h):
        print(f"[Region] ({left},{top}) {w}x{h}")
        self._region = (left, top, w, h)

        if self._capture is None:
            self._capture = ScreenCapture(self._region)
            self._capture.start()
            self._worker = AnalysisWorker(self._capture, self._detector, self._emotion)
            self._worker.result_ready.connect(self._on_result, Qt.QueuedConnection)
            self._worker.start()
            if self._audio.is_available:
                self._audio.start()
            self._subtitle_mgr.start()
        else:
            self._capture.update_region(self._region)

        # Position panel BEFORE showing
        screen = QApplication.primaryScreen().geometry()
        px = left + w + 16
        if px + 420 > screen.right():
            px = left - 420 - 16
        py = max(10, min(top, screen.bottom() - 600))
        self._panel.move(px, py)
        if not self._panel.isVisible():
            self._panel.show()
        self._panel.raise_()
        self._panel.activateWindow()
        self._panel.update_status("Analyzing...")

    def _on_result(self, r):
        now = time.time()
        if now - self._last_ui < 0.066:
            return
        self._last_ui = now

        faces = r.get("faces", [])
        emo = r.get("emotion")
        trend = r.get("trend")

        if faces:
            self._last_face = faces[0]["face_img"]
            self._panel.update_face(self._last_face)
            if emo:
                self._last_emo = emo
                self._panel.update_emotions(emo["emotions"], emo["dominant"])
                latest = self._subtitle_mgr.get_latest(1)
                text = latest[0].text if latest else ""
                cred = self._credibility.analyze(emo, trend, text)
                self._last_cred = cred
                self._panel.update_credibility(cred["score"], cred["label"], cred["analysis"])
        elif self._last_face is not None:
            self._panel.update_face(self._last_face)
            if self._last_emo:
                self._panel.update_emotions(self._last_emo["emotions"], self._last_emo["dominant"])
            if self._last_cred:
                self._panel.update_credibility(self._last_cred["score"], self._last_cred["label"], self._last_cred["analysis"])

        self._panel.update_fps(self._capture.fps if self._capture else 0)

    def _poll_subtitles(self):
        if not self._subtitle_mgr:
            return
        q = self._subtitle_mgr.queue
        while not q.empty():
            try:
                entry = q.get_nowait()
                if hasattr(entry, 'text'):
                    cred_score = self._last_cred["score"] if self._last_cred else 0.5
                    self._panel.add_subtitle(entry.text, cred=cred_score)
            except Exception:
                break

    def _on_lang_change(self, lang):
        config.TRANSCRIPTION_LANGUAGE = lang if lang else None
        print(f"[Lang] Set to: {config.TRANSCRIPTION_LANGUAGE}")

    def run(self):
        self._hotkeys = HotkeyManager()
        self._hotkeys.register(
            on_toggle=lambda: QTimer.singleShot(0, self._toggle_selector),
            on_quit=lambda: QTimer.singleShot(0, self._quit),
        )
        self._selector.start_selection()
        print("\nDrag to select a region.\n")
        try:
            sys.exit(self._app.exec_())
        except KeyboardInterrupt:
            self._quit()

    def _toggle_selector(self):
        if self._selector.isVisible():
            self._selector.hide()
        else:
            self._selector.start_selection()

    def _quit(self):
        print("\nShutting down...")
        if self._worker: self._worker.stop()
        if self._capture: self._capture.stop()
        if self._audio: self._audio.stop()
        if self._subtitle_mgr: self._subtitle_mgr.stop()
        if self._hotkeys: self._hotkeys.stop()
        self._app.quit()


def main():
    app = App()
    app.run()

if __name__ == "__main__":
    main()
