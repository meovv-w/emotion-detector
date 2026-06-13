"""
Screen Capture — DXcam (GPU-accelerated, ~239 FPS).
Falls back to mss if dxcam unavailable.
"""

import threading
import numpy as np
import config


class ScreenCapture:
    def __init__(self, region):
        self.region = region
        self._frame = None
        self._lock = threading.Lock()
        self._running = False
        self._thread = None
        self._fps = 0
        self._frame_count = 0
        self._camera = None

    @property
    def latest_frame(self):
        with self._lock:
            return self._frame

    @property
    def fps(self):
        return self._fps

    def start(self):
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False
        if self._camera:
            try:
                self._camera.stop()
                self._camera.release()
            except Exception:
                pass
        if self._thread:
            self._thread.join(timeout=2)

    def update_region(self, region):
        self.region = region
        # Restart capture with new region
        if self._running:
            self.stop()
            self._running = True
            self._thread = threading.Thread(target=self._run, daemon=True)
            self._thread.start()

    def _run(self):
        import time
        try:
            import dxcam
            self._camera = dxcam.create(output_color="BGR")
            self._camera.start(
                region=self.region,
                target_fps=config.CAPTURE_FPS,
                video_mode=True,
            )
            print("[Capture] Using DXcam (GPU)")

            while self._running:
                frame = self._camera.get_latest_frame()
                if frame is not None:
                    with self._lock:
                        self._frame = frame
                    self._frame_count += 1
                    # FPS calculation
                    now = time.time()
                    if not hasattr(self, '_fps_timer'):
                        self._fps_timer = now
                        self._fps_count = 0
                    self._fps_count += 1
                    elapsed = now - self._fps_timer
                    if elapsed >= 1.0:
                        self._fps = self._fps_count / elapsed
                        self._fps_count = 0
                        self._fps_timer = now
                time.sleep(1.0 / config.CAPTURE_FPS / 2)

            self._camera.stop()
            self._camera.release()

        except ImportError:
            print("[Capture] dxcam not available, falling back to mss")
            self._run_mss()
        except Exception as e:
            print(f"[Capture] dxcam error: {e}, falling back to mss")
            self._run_mss()

    def _run_mss(self):
        import time
        import mss
        import cv2

        sct = mss.mss()
        interval = 1.0 / config.CAPTURE_FPS

        while self._running:
            try:
                left, top, w, h = self.region
                monitor = {"left": left, "top": top, "width": w, "height": h}
                img = np.array(sct.grab(monitor))
                frame = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
                with self._lock:
                    self._frame = frame
                self._frame_count += 1
                now = time.time()
                if not hasattr(self, '_fps_timer'):
                    self._fps_timer = now
                    self._fps_count = 0
                self._fps_count += 1
                elapsed = now - self._fps_timer
                if elapsed >= 1.0:
                    self._fps = self._fps_count / elapsed
                    self._fps_count = 0
                    self._fps_timer = now
            except Exception as e:
                print(f"[Capture] Error: {e}")
            time.sleep(interval)
