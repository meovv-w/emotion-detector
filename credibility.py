"""
Credibility Analysis Engine.
Combines facial emotion analysis with linguistic signals to estimate
the truthfulness and emotional state of the speaker.

Signals:
  1. Emotion Confidence — how clear/decisive the facial expression is
  2. Emotion Consistency — how stable emotions are over time
  3. Micro-expressions — brief contradictory emotional flashes
  4. Text-Emotion Match — do face emotions align with speech content
"""

import time
import numpy as np
from collections import deque
import config


class CredibilityAnalyzer:
    """Analyzes credibility based on multimodal signals."""

    def __init__(self):
        self._emotion_history = deque(maxlen=config.CREDIBILITY_WINDOW)
        self._credibility_history = deque(maxlen=100)
        self._last_analysis = None

    def analyze(
        self,
        current_emotion: dict | None,
        emotion_trend: dict | None,
        transcript_text: str = "",
    ) -> dict:
        """
        Compute credibility score from multiple signals.

        Returns:
            {
                "score": float (0-1, higher = more credible),
                "label": str,
                "signals": {str: float},
                "emotion_tag": str,
                "analysis": str,
            }
        """
        signals = {}
        details = []

        # === Signal 1: Emotion Confidence ===
        if current_emotion:
            conf = current_emotion.get("confidence", 0.5)
            signals["emotion_confidence"] = conf
            # Low confidence in detected emotion → harder to read → slightly lower credibility
            if conf < 0.3:
                details.append("表情模糊，难以判断")
        else:
            signals["emotion_confidence"] = 0.5
            details.append("未检测到面部")

        # === Signal 2: Emotion Consistency ===
        if emotion_trend and emotion_trend.get("frame_count", 0) >= 3:
            volatility = emotion_trend.get("volatility", 0)
            # Use a much higher threshold — small fluctuations are normal
            # Only flag significant changes (>0.3 total shift)
            consistency = max(0.0, min(1.0, 1.0 - max(0, volatility - 0.15) * 3))
            signals["emotion_consistency"] = consistency

            if volatility > 0.5:
                details.append("情绪波动大")
            elif volatility < 0.2:
                details.append("情绪稳定")
        else:
            signals["emotion_consistency"] = 0.5

        # === Signal 3: Micro-expression Detection ===
        micro_score = self._detect_micro_expressions(current_emotion)
        signals["micro_expression"] = micro_score
        if micro_score < 0.4:
            details.append("检测到微表情矛盾")

        # === Signal 4: Text-Emotion Match ===
        text_match = self._text_emotion_match(current_emotion, transcript_text)
        signals["text_emotion_match"] = text_match
        if text_match < 0.4:
            details.append("表情与言语不一致")

        # === Composite Score ===
        weights = config.CRED_WEIGHTS
        score = sum(
            signals.get(k, 0.5) * w
            for k, w in weights.items()
        )
        score = max(0.0, min(1.0, score))

        # Determine label
        if score >= 0.75:
            label = "高可信"
        elif score >= 0.55:
            label = "较可信"
        elif score >= 0.4:
            label = "存疑"
        else:
            label = "低可信"

        # Determine emotion tag
        emotion_tag = "neutral"
        if current_emotion:
            emotion_tag = current_emotion.get("dominant", "neutral")

        # Check for hidden anger (masking)
        hidden_anger = self._detect_hidden_anger(current_emotion, emotion_trend)
        if hidden_anger:
            details.append("⚠️ 可能在压抑愤怒")
            score *= 0.85  # Reduce credibility if masking emotions

        # Check for deception signals
        deception_signals = self._detect_deception_signals(current_emotion, emotion_trend, transcript_text)
        if deception_signals:
            details.extend(deception_signals)
            score *= 0.9

        analysis_text = " | ".join(details) if details else "正常"

        result = {
            "score": round(score, 3),
            "label": label,
            "signals": signals,
            "emotion_tag": emotion_tag,
            "analysis": analysis_text,
            "hidden_anger": hidden_anger,
            "timestamp": time.time(),
        }

        self._last_analysis = result
        self._credibility_history.append(result)
        return result

    def _detect_micro_expressions(self, current: dict | None) -> float:
        """
        Detect micro-expressions: brief contradictory emotional flashes.
        Returns score 0-1 (higher = fewer contradictions = more credible).
        """
        if not current or len(self._emotion_history) < 5:
            return 0.5

        recent = list(self._emotion_history)[-5:]
        dominant = current.get("dominant", "neutral")

        # Check for rapid switches between opposite emotions
        opposites = {
            "happy": ["sad", "angry", "fear"],
            "sad": ["happy", "surprise"],
            "angry": ["happy", "neutral"],
            "fear": ["happy", "neutral"],
            "surprise": ["neutral"],
            "neutral": [],
        }

        contradiction_count = 0
        for entry in recent:
            prev_dom = entry.get("dominant", "neutral")
            if dominant in opposites.get(prev_dom, []):
                contradiction_count += 1

        if len(recent) == 0:
            return 0.5

        contradiction_ratio = contradiction_count / len(recent)
        return max(0.0, 1.0 - contradiction_ratio * 1.5)

    def _text_emotion_match(self, emotion: dict | None, text: str) -> float:
        """Check if facial emotion matches the sentiment of the text."""
        if not emotion or not text:
            return 0.5

        # Simple keyword-based sentiment mapping
        text_lower = text.lower()
        text_emotion = "neutral"

        happy_words = ["happy", "great", "wonderful", "love", "amazing", "good", "excellent", "fantastic", "nice", "yes", "好的", "太好了", "喜欢"]
        sad_words = ["sad", "sorry", "unfortunately", "miss", "terrible", "bad", "awful", "难过", "遗憾", "对不起"]
        angry_words = ["angry", "hate", "annoying", "stupid", "wrong", "furious", "生气", "讨厌", "烦"]
        fear_words = ["worried", "afraid", "scared", "nervous", "anxious", "担心", "害怕", "紧张"]
        surprise_words = ["wow", "amazing", "incredible", "unbelievable", "really", "天啊", "不会吧", "真的吗"]

        for word in happy_words:
            if word in text_lower:
                text_emotion = "happy"
                break
        for word in sad_words:
            if word in text_lower:
                text_emotion = "sad"
                break
        for word in angry_words:
            if word in text_lower:
                text_emotion = "angry"
                break
        for word in fear_words:
            if word in text_lower:
                text_emotion = "fear"
                break
        for word in surprise_words:
            if word in text_lower:
                text_emotion = "surprise"
                break

        face_emotion = emotion.get("dominant", "neutral")

        if face_emotion == text_emotion:
            return 0.9  # Good match
        elif face_emotion == "neutral":
            return 0.6  # Neutral face is acceptable
        elif text_emotion == "neutral":
            return 0.7  # Neutral text, expressive face
        else:
            return 0.3  # Mismatch

    def _detect_hidden_anger(self, current: dict | None, trend: dict | None) -> bool:
        """
        Detect if someone might be suppressing anger.
        Signs: neutral face with traces of anger, forced smile.
        """
        if not current:
            return False

        emotions = current.get("emotions", {})
        dominant = current.get("dominant", "neutral")

        # Hidden anger: face says neutral/happy but anger score is elevated
        if dominant in ("neutral", "happy") and emotions.get("angry", 0) > 0.15:
            return True

        # Forced smile: happy detected but with sadness/fear underneath
        if dominant == "happy":
            if emotions.get("sad", 0) > 0.15 or emotions.get("fear", 0) > 0.15:
                return True

        return False

    def _detect_deception_signals(
        self, current: dict | None, trend: dict | None, text: str
    ) -> list[str]:
        """Detect potential deception signals."""
        signals = []

        if not current:
            return signals

        emotions = current.get("emotions", {})

        # Elevated fear + neutral = possible deception
        if emotions.get("fear", 0) > 0.2 and current.get("dominant") == "neutral":
            signals.append("⚠️ 紧张微表情")

        # Sudden spike in surprise (could be feigned)
        if trend and trend.get("volatility", 0) > 0.5:
            if emotions.get("surprise", 0) > 0.3:
                signals.append("⚠️ 情绪突变")

        # Excessive blinking would need video analysis — skip for now

        return signals

    def get_history(self) -> list[dict]:
        """Get credibility analysis history."""
        return list(self._credibility_history)
