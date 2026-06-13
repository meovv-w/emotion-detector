"""
Face Detection — YuNet (OpenCV built-in, ~5ms on CPU).
Fastest CPU face detector with good accuracy.
"""

import numpy as np
import cv2
from pathlib import Path
import config


class FaceDetector:
    def __init__(self):
        self._net = None
        self._loaded = False

    def load(self) -> bool:
        try:
            # YuNet is built into OpenCV 4.5.4+
            model_path = str(config.MODELS_DIR / "yunet.onnx")
            if not Path(model_path).exists():
                self._download_yunet(model_path)

            self._net = cv2.FaceDetectorYN.create(
                model_path,
                "",
                (320, 320),
                score_threshold=0.5,
                nms_threshold=0.3,
                top_k=5000,
            )
            self._loaded = True
            print("[FaceDetector] YuNet loaded")
            return True
        except Exception as e:
            print(f"[FaceDetector] YuNet failed: {e}, trying DNN fallback")
            return self._load_dnn_fallback()

    def _download_yunet(self, path):
        import urllib.request
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        url = "https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx"
        print("[FaceDetector] Downloading YuNet model...")
        urllib.request.urlretrieve(url, path)
        print("[FaceDetector] YuNet downloaded")

    def _load_dnn_fallback(self):
        """Fallback to OpenCV DNN SSD if YuNet unavailable."""
        try:
            proto = config.FACE_PROTO
            model = config.FACE_MODEL
            if not proto.exists() or not model.exists():
                self._download_models()
            self._net = cv2.dnn.readNetFromCaffe(str(proto), str(model))
            self._net.setPreferableBackend(cv2.dnn.DNN_BACKEND_OPENCV)
            self._net.setPreferableTarget(cv2.dnn.DNN_TARGET_CPU)
            self._loaded = True
            self._fallback = True
            print("[FaceDetector] Using DNN SSD fallback")
            return True
        except Exception as e:
            print(f"[FaceDetector] All methods failed: {e}")
            return False

    def _download_models(self):
        import urllib.request
        config.MODELS_DIR.mkdir(parents=True, exist_ok=True)
        proto_url = "https://raw.githubusercontent.com/opencv/opencv/master/samples/dnn/face_detector/deploy.prototxt"
        model_url = "https://raw.githubusercontent.com/opencv/opencv_3rdparty/dnn_samples_face_detector_20170830/res10_300x300_ssd_iter_140000.caffemodel"
        urllib.request.urlretrieve(proto_url, str(config.FACE_PROTO))
        urllib.request.urlretrieve(model_url, str(config.FACE_MODEL))

    def detect(self, frame):
        if not self._loaded or frame is None:
            return []

        h, w = frame.shape[:2]
        if h < 10 or w < 10:
            return []

        if hasattr(self, '_fallback') and self._fallback:
            return self._detect_dnn(frame, w, h)

        # YuNet detection
        try:
            self._net.setInputSize((w, h))
            ok, faces = self._net.detect(frame)
            if not ok or faces is None:
                return []

            results = []
            for face in faces:
                x, y, fw, fh = int(face[0]), int(face[1]), int(face[2]), int(face[3])
                conf = float(face[4])
                if conf < 0.5:
                    continue
                x1 = max(0, x)
                y1 = max(0, y)
                x2 = min(w, x + fw)
                y2 = min(h, y + fh)
                if (x2 - x1) < config.MIN_FACE_SIZE or (y2 - y1) < config.MIN_FACE_SIZE:
                    continue
                face_img = frame[y1:y2, x1:x2].copy()
                results.append({
                    "bbox": (x1, y1, x2, y2),
                    "confidence": conf,
                    "face_img": face_img,
                })
            results.sort(key=lambda f: (f["bbox"][2]-f["bbox"][0])*(f["bbox"][3]-f["bbox"][1]), reverse=True)
            return results
        except Exception:
            return []

    def _detect_dnn(self, frame, w, h):
        """DNN SSD fallback."""
        blob = cv2.dnn.blobFromImage(cv2.resize(frame, (300, 300)), 1.0, (300, 300), (104.0, 177.0, 123.0))
        self._net.setInput(blob)
        detections = self._net.forward()
        faces = []
        for i in range(detections.shape[2]):
            conf = detections[0, 0, i, 2]
            if conf < config.FACE_CONFIDENCE_THRESHOLD:
                continue
            box = detections[0, 0, i, 3:7] * np.array([w, h, w, h])
            x1, y1, x2, y2 = box.astype(int)
            x1, y1 = max(0, x1), max(0, y1)
            x2, y2 = min(w, x2), min(h, y2)
            if (x2-x1) < config.MIN_FACE_SIZE or (y2-y1) < config.MIN_FACE_SIZE:
                continue
            face_img = frame[y1:y2, x1:x2].copy()
            faces.append({"bbox": (x1, y1, x2, y2), "confidence": float(conf), "face_img": face_img})
        faces.sort(key=lambda f: (f["bbox"][2]-f["bbox"][0])*(f["bbox"][3]-f["bbox"][1]), reverse=True)
        return faces
