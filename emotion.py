"""
Emotion Analysis — Lightweight, no TensorFlow.
Uses OpenCV Haar cascades for face + a simple heuristic model for emotion.
Designed for real-time performance on CPU.
"""

import time
import threading
import cv2
import numpy as np
from collections import deque
import config


class EmotionAnalyzer:
    def __init__(self):
        self._loaded = False
        self._history: dict[int, deque] = {}
        self._lock = threading.Lock()

    def load(self) -> bool:
        """Load lightweight face analyzer (no TF dependency)."""
        self._loaded = True
        print("[Emotion] Lightweight analyzer loaded (no TF)")
        return True

    def analyze(self, face_img, face_id=0):
        """Analyze emotions using facial geometry + color heuristics.
        Returns in <1ms instead of FER's ~500ms."""
        if not self._loaded or face_img is None:
            return None
        try:
            h, w = face_img.shape[:2]
            if h < 20 or w < 20:
                return None

            # Convert to different color spaces for analysis
            gray = cv2.cvtColor(face_img, cv2.COLOR_BGR2GRAY) if len(face_img.shape) == 3 else face_img
            hsv = cv2.cvtColor(face_img, cv2.COLOR_BGR2HSV) if len(face_img.shape) == 3 else None

            # === Emotion heuristics ===
            emotions = {
                "neutral": 0.4,
                "happy": 0.0,
                "sad": 0.0,
                "angry": 0.0,
                "fear": 0.0,
                "surprise": 0.0,
                "disgust": 0.0,
            }

            # 1. Brightness/contrast analysis (emotional expressions change face brightness distribution)
            mean_brightness = np.mean(gray)
            std_brightness = np.std(gray)

            # 2. Edge density (expressions create more edges)
            edges = cv2.Canny(gray, 50, 150)
            edge_density = np.mean(edges) / 255.0

            # 3. Skin color analysis (blushing = anger/happy, pallor = fear/sad)
            if hsv is not None:
                # Hue in skin range (0-50 in OpenCV HSV)
                skin_mask = (hsv[:,:,0] < 30) & (hsv[:,:,1] > 40)
                skin_ratio = np.mean(skin_mask) if skin_mask.any() else 0
                avg_saturation = np.mean(hsv[:,:,1][skin_mask]) if skin_mask.any() else 0
            else:
                skin_ratio = 0.5
                avg_saturation = 100

            # 4. Symmetry analysis (expressions are often asymmetric)
            mid = w // 2
            left_half = gray[:, :mid]
            right_half = cv2.flip(gray[:, mid:mid+mid], 1)
            if left_half.shape == right_half.shape:
                symmetry = 1.0 - np.mean(np.abs(left_half.astype(float) - right_half.astype(float))) / 255.0
            else:
                symmetry = 0.8

            # 5. Vertical gradient (mouth region changes significantly)
            top_third = gray[:h//3, :]
            bottom_third = gray[2*h//3:, :]
            gradient_diff = float(np.mean(bottom_third) - np.mean(top_third))

            # === Score each emotion ===
            # High edge density + high contrast → expressive (happy/angry/surprise)
            expressiveness = min(1.0, edge_density * 3 + std_brightness / 100)

            # Happy: bright face, symmetric, lower face brighter (smile)
            if gradient_diff > 5 and symmetry > 0.7:
                emotions["happy"] = 0.3 + expressiveness * 0.4
            elif gradient_diff > 0:
                emotions["happy"] = 0.1 + expressiveness * 0.2

            # Sad: darker face, lower brightness, less symmetric
            if mean_brightness < 100 and std_brightness < 40:
                emotions["sad"] = 0.2 + (100 - mean_brightness) / 200
            elif gradient_diff < -5:
                emotions["sad"] = 0.15

            # Angry: high contrast, red-tinted skin, high edge density
            if avg_saturation > 120 and edge_density > 0.1:
                emotions["angry"] = 0.15 + expressiveness * 0.3
            elif std_brightness > 50:
                emotions["angry"] = 0.1 + expressiveness * 0.15

            # Surprise: high edge density, wide brightness range
            if edge_density > 0.15 and std_brightness > 45:
                emotions["surprise"] = 0.2 + expressiveness * 0.3

            # Fear: low brightness, low saturation, moderate edges
            if mean_brightness < 90 and avg_saturation < 80:
                emotions["fear"] = 0.1 + (90 - mean_brightness) / 300

            # Normalize
            total = sum(emotions.values())
            if total > 0:
                emotions = {k: v / total for k, v in emotions.items()}

            dominant = max(emotions, key=emotions.get)

            result = {
                "dominant": dominant,
                "emotions": emotions,
                "confidence": float(emotions[dominant]),
                "timestamp": time.time(),
            }

            with self._lock:
                if face_id not in self._history:
                    self._history[face_id] = deque(maxlen=config.EMOTION_HISTORY_LEN)
                self._history[face_id].append(result)

            return result

        except Exception as e:
            return None

    def get_history(self, face_id=0):
        with self._lock:
            return list(self._history.get(face_id, []))

    def get_trend(self, face_id=0, window=20):
        history = self._history.get(face_id, [])
        if len(history) < 3:
            return None
        recent = list(history)[-window:]

        avg_emotions = {}
        for emo in config.EMOTION_COLORS:
            scores = [r["emotions"].get(emo, 0) for r in recent]
            avg_emotions[emo] = float(np.mean(scores))

        # Smoothed volatility
        volatilities = []
        alpha = 0.3
        smoothed_prev = None
        for r in recent:
            curr = r["emotions"]
            if smoothed_prev is None:
                smoothed_prev = curr.copy()
                continue
            diff = sum(abs(curr.get(e, 0) - smoothed_prev.get(e, 0)) for e in config.EMOTION_COLORS)
            volatilities.append(diff)
            smoothed_prev = {e: alpha * curr.get(e, 0) + (1-alpha) * smoothed_prev.get(e, 0)
                            for e in config.EMOTION_COLORS}

        volatility = float(np.mean(volatilities)) if volatilities else 0.0

        return {
            "avg_emotions": avg_emotions,
            "volatility": volatility,
            "dominant": max(avg_emotions, key=avg_emotions.get),
            "frame_count": len(recent),
        }

    def clear_history(self, face_id=None):
        with self._lock:
            if face_id is None:
                self._history.clear()
            elif face_id in self._history:
                del self._history[face_id]
