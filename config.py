"""
Configuration for Real-Time Emotion & Credibility Analyzer
"""

import os
from pathlib import Path

# ============================================================
#  Paths
# ============================================================
BASE_DIR = Path(__file__).parent
MODELS_DIR = BASE_DIR / "models"
SCREENSHOTS_DIR = BASE_DIR / "screenshots"

# OpenCV DNN face detection model files
FACE_PROTO = MODELS_DIR / "deploy.prototxt"
FACE_MODEL = MODELS_DIR / "res10_300x300_ssd_iter_140000.caffemodel"

# ============================================================
#  Screen Capture
# ============================================================
CAPTURE_FPS = 20            # Target capture frame rate
ANALYSIS_EVERY_N = 3        # Run face/emotion every N frames (~7 fps at 20)
FRAME_SCALE = 0.5           # Downscale factor for detection (0.5 = half size)

# ============================================================
#  Face Detection
# ============================================================
FACE_CONFIDENCE_THRESHOLD = 0.5
MIN_FACE_SIZE = 30          # Minimum face pixel size to consider

# ============================================================
#  Emotion Analysis
# ============================================================
EMOTION_HISTORY_LEN = 60    # Number of frames to keep for trend analysis
CREDIBILITY_WINDOW = 30     # Frames for credibility rolling window

# Emotion labels and their associated colors
EMOTION_COLORS = {
    "angry":    "#e74c3c",
    "disgust":  "#8e44ad",
    "fear":     "#9b59b6",
    "happy":    "#2ecc71",
    "sad":      "#3498db",
    "surprise": "#f39c12",
    "neutral":  "#95a5a6",
}

# ============================================================
#  Audio & Transcription
# ============================================================
SAMPLE_RATE = 16000
CHANNELS = 1
CHUNK_DURATION_S = 3.0      # Seconds of audio per transcription chunk
VAD_AGGRESSIVENESS = 2      # 0-3, higher = more aggressive filtering
SILENCE_TIMEOUT_S = 1.5     # Seconds of silence before ending segment
MAX_RECORD_SECONDS = 3600   # Max recording length
TRANSCRIPTION_LANGUAGE = "zh"  # Set language: zh/en/ja/ko etc. None = auto-detect

# Whisper model size: tiny / base / small / medium / large-v3
WHISPER_MODEL = "small"
WHISPER_DEVICE = "cuda"     # "cuda" or "cpu"
WHISPER_COMPUTE = "float16" # "float16" for GPU, "int8" for CPU

# ============================================================
#  Credibility Analysis
# ============================================================
# Weights for different credibility signals
CRED_WEIGHTS = {
    "emotion_confidence":  0.25,  # How confident is the emotion detection
    "emotion_consistency": 0.25,  # How stable are emotions over time
    "micro_expression":    0.25,  # Brief contradictory expressions
    "text_emotion_match":  0.25,  # Do face emotions match speech content
}

# ============================================================
#  UI / Overlay
# ============================================================
UI_FONT_FAMILY = "Microsoft YaHei UI, Segoe UI, Arial"
UI_FONT_SIZE = 13
UI_OPACITY = 0.92
UI_BORDER_RADIUS = 12
UI_PANEL_WIDTH = 380
UI_PANEL_MIN_HEIGHT = 500

# Hotkey to toggle region selector
HOTKEY_COMBO = {"ctrl", "shift", "space"}

# ============================================================
#  API (optional external AI enhancement)
# ============================================================
API_ENABLED = False
API_PROVIDER = "openai"     # openai / gemini / local
API_KEY = ""
API_BASE_URL = ""
API_MODEL = "gpt-4o-mini"

# ============================================================
#  Subtitle Scraping
# ============================================================
SUBTITLE_SCRAPE_ENABLED = True
SUBTITLE_SCRAPE_INTERVAL = 0.5  # seconds between scrape attempts

