"""Facial expression (Phase IV rubric item *Facial Expression monitoring and Adaptive interface*).

FER+ (Barsoum et al., 2016; ONNX model zoo) classifies the largest face's crop into 8
emotions. Single frames are noisy, so the class probabilities are smoothed with an
exponential moving average (half-life 1.5 s) and an emotion is only reported once it has
stayed on top for 2 s. The interface adapts in the context module (rule R13): theme tint,
suggested playlist, and the Happy Moments / frown-skip CRUD rules.

Sends emotion_changed {emotion, confidence}; writes shared["emotion"].
"""
import math

import numpy as np

LABELS = ["neutral", "happy", "surprise", "sad", "angry", "disgust", "fear", "contempt"]


def preprocess(crop_bgr):
    """FER+ wants a 64x64 grayscale image, shape (1, 1, 64, 64), float32 in 0..255."""
    import cv2
    gray = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2GRAY) if crop_bgr.ndim == 3 else crop_bgr
    return cv2.resize(gray, (64, 64)).astype(np.float32)[None, None]


class FerPlus:
    def __init__(self, model_path):
        import cv2
        self.net = cv2.dnn.readNetFromONNX(str(model_path))

    def __call__(self, crop_bgr):
        self.net.setInput(preprocess(crop_bgr))
        logits = self.net.forward().ravel()
        e = np.exp(logits - logits.max())
        return e / e.sum()


class EmotionStage:
    name = "emotion"

    def __init__(self, classifier, every=3, half_life_s=1.5, hold_s=2.0):
        self.classifier, self.every = classifier, every
        self.half_life_s, self.hold_s = half_life_s, hold_s
        self._frame = 0
        self._probs, self._last_t = None, None
        self._candidate, self._since = None, None
        self.current = None

    def process(self, frame, now, shared):
        faces = shared.get("faces") or []
        crop = getattr(faces[0], "crop", None) if faces else None
        out = []
        if crop is not None and self._frame % self.every == 0:
            p = np.asarray(self.classifier(crop), dtype=np.float64)
            if self._probs is None:
                self._probs = p
            else:
                alpha = 1.0 - math.pow(0.5, (now - self._last_t) / self.half_life_s)
                self._probs = (1 - alpha) * self._probs + alpha * p
            self._last_t = now
            top = LABELS[int(np.argmax(self._probs))]
            if top != self._candidate:
                self._candidate, self._since = top, now
            if now - self._since >= self.hold_s and top != self.current:
                self.current = top
                out.append(("emotion_changed", {"emotion": top, "confidence": round(float(self._probs.max()), 3)}))
        self._frame += 1
        shared["emotion"] = self.current
        return out

    def draw(self, frame, shared, mirror=False):
        import cv2
        if self.current:
            cv2.putText(frame, f"emotion: {self.current}", (16, frame.shape[0] - 20), cv2.FONT_HERSHEY_SIMPLEX,
                        0.6, (32, 176, 255), 2, cv2.LINE_AA)
