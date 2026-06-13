"""
Subtitle Manager — handles streaming transcription results.
Fixed: partial results are properly forwarded to UI.
"""

import time
import queue
import threading
import re
import config


class SubtitleEntry:
    def __init__(self, text, source="vosk", timestamp=None):
        self.text = text
        self.source = source
        self.timestamp = timestamp or time.time()
        self.is_partial = False


class SubtitleManager:
    def __init__(self, audio_transcriber=None):
        self._transcriber = audio_transcriber
        self._queue = queue.Queue()
        self._running = False
        self._thread = None
        self._last_partial = ""  # Track last partial to avoid duplicates

    @property
    def queue(self):
        return self._queue

    def start(self):
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=2)

    def _run(self):
        while self._running:
            if self._transcriber and self._transcriber.is_available:
                try:
                    result = self._transcriber.transcript_queue.get_nowait()
                    text = result.get("text", "").strip()
                    is_partial = result.get("partial", False)

                    if not text:
                        continue

                    text = re.sub(r'\s+', ' ', text).strip()

                    if is_partial:
                        # Only emit partial if text changed
                        if text == self._last_partial:
                            continue
                        self._last_partial = text
                        entry = SubtitleEntry(text, "partial")
                        entry.is_partial = True
                    else:
                        # Final result — clear partial tracking
                        self._last_partial = ""
                        entry = SubtitleEntry(text, "final")

                    self._queue.put(entry)
                except queue.Empty:
                    pass
            time.sleep(0.05)

    def get_latest(self, count=1):
        """Not used for streaming — kept for compatibility."""
        return []
