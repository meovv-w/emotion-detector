"""
Audio Capture & Real-Time Transcription — Whisper Medium on GPU.
Best Chinese accuracy. Uses chunked streaming for low latency.
"""

import time
import queue
import threading
import numpy as np
import config


class AudioTranscriber:
    def __init__(self):
        self._model = None
        self._transcript_queue = queue.Queue()
        self._running = False
        self._thread = None
        self._available = False

    @property
    def transcript_queue(self):
        return self._transcript_queue

    @property
    def is_available(self):
        return self._available

    def load(self) -> bool:
        try:
            from faster_whisper import WhisperModel
            print("[Audio] Loading Whisper medium (GPU)...")
            self._model = WhisperModel(
                "medium",
                device="cuda",
                compute_type="float16",
            )
            self._available = True
            print("[Audio] Whisper medium ready (CUDA)")
            return True
        except Exception as e:
            print(f"[Audio] Whisper medium failed: {e}")
            try:
                self._model = WhisperModel("medium", device="cpu", compute_type="int8")
                self._available = True
                print("[Audio] Whisper medium ready (CPU)")
                return True
            except Exception:
                return False

    def start(self):
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=3)

    def _run(self):
        try:
            import pyaudiowpatch as pyaudio
        except ImportError:
            return

        p = pyaudio.PyAudio()
        try:
            host_api = p.get_host_api_info_by_type(pyaudio.paWASAPI)
            default_speakers = p.get_device_info_by_index(host_api["defaultOutputDevice"])
            loopback = None
            for lb in p.get_loopback_device_info_generator():
                if default_speakers["name"] in lb["name"]:
                    loopback = lb
                    break
            if not loopback:
                print("[Audio] No loopback!")
                p.terminate()
                return

            sr = int(loopback["defaultSampleRate"])
            ch = loopback["maxInputChannels"]
            print(f"[Audio] Loopback: {loopback['name']}")

            stream = p.open(
                format=pyaudio.paFloat32,
                channels=ch,
                rate=sr,
                input=True,
                input_device_index=loopback["index"],
                frames_per_buffer=int(sr * 0.1),
            )

            chunk = int(sr * 0.1)  # 100ms
            buffer = np.array([], dtype=np.float32)
            BUFFER_MAX = 3.0  # Transcribe every 3 seconds
            SILENCE_THRESH = 0.005
            last_speech = time.time()

            while self._running:
                try:
                    data = stream.read(chunk, exception_on_overflow=False)
                except Exception:
                    continue

                audio = np.frombuffer(data, dtype=np.float32)
                if ch > 1:
                    audio = audio.reshape(-1, ch).mean(axis=1)

                # Resample to 16kHz
                if sr != 16000:
                    ratio = 16000 / sr
                    new_len = int(len(audio) * ratio)
                    audio = np.interp(np.linspace(0, len(audio)-1, new_len), np.arange(len(audio)), audio)

                buffer = np.concatenate([buffer, audio])
                buffer_dur = len(buffer) / 16000.0

                # Check for speech
                energy = np.sqrt(np.mean(audio ** 2))
                if energy > SILENCE_THRESH:
                    last_speech = time.time()

                # Transcribe when buffer is full or long silence after speech
                silence_timeout = (time.time() - last_speech) > 1.5
                if buffer_dur >= BUFFER_MAX or (silence_timeout and buffer_dur >= 0.5):
                    if len(buffer) > 16000 * 0.3:  # At least 0.3s
                        self._transcribe(buffer)
                    buffer = np.array([], dtype=np.float32)

        except Exception as e:
            print(f"[Audio] Error: {e}")
        finally:
            if len(buffer) > 16000 * 0.3:
                self._transcribe(buffer)
            stream.stop_stream()
            stream.close()
            p.terminate()

    def _transcribe(self, audio):
        if self._model is None:
            return
        try:
            audio = audio.astype(np.float32)
            segments, info = self._model.transcribe(
                audio,
                language="zh",
                beam_size=5,
                vad_filter=True,
                vad_parameters=dict(min_silence_duration_ms=300, speech_pad_ms=200),
            )
            text = " ".join(s.text.strip() for s in segments).strip()
            if text and len(text) > 1:
                self._transcript_queue.put({"text": text, "timestamp": time.time()})
                print(f"[Transcript] {text[:80]}")
        except Exception as e:
            print(f"[Audio] Transcribe error: {e}")
