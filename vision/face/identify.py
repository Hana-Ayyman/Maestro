"""Face identification (Phase IV rubric item *Capture user ID using Face Identification*).

OpenCV's YuNet finds faces; SFace turns the largest one into a 128-d embedding, which is
compared (cosine similarity) with the embeddings enrolled for U1-U5 (vision/face/enroll.py).
At or above 0.363 (SFace's published threshold) it is that user; below, "unknown", and
the Levi-Hassner models estimate gender and age band for the guest theme (context-rules R11, R15).

Sends face_identified {user_id, score, gender, age_band, estimated} once the identity has
been stable for 1 s, again when it changes, and face_lost {user_id} after 3 s without a face.
Writes shared["faces"] (largest first, with a crop for the emotion stage).
"""
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

SFACE_THRESHOLD = 0.363
AGE_BUCKETS = ["(0-2)", "(4-6)", "(8-12)", "(15-20)", "(25-32)", "(38-43)", "(48-53)", "(60-100)"]
ENROLLED_DIR = Path(__file__).resolve().parent / "enrolled"


@dataclass
class FaceBox:
    bbox: tuple                 # x, y, w, h
    row: object = None          # YuNet's raw row (landmarks), used by SFace's alignCrop
    tag: object = None          # test hook
    crop: object = None
    user_id: str = None
    score: float = 0.0
    extra: dict = field(default_factory=dict)

    @property
    def area(self):
        return self.bbox[2] * self.bbox[3]


def age_band_of(bucket):
    i = AGE_BUCKETS.index(bucket)
    return "child" if i <= 2 else "senior" if i == len(AGE_BUCKETS) - 1 else "adult"


def match(embedding, enrolled, threshold=SFACE_THRESHOLD):
    """(user_id, cosine score) of the closest enrolled user, or ("unknown", score)."""
    e = np.asarray(embedding, dtype=np.float64).ravel()
    e = e / (np.linalg.norm(e) or 1.0)
    best, best_score = "unknown", -1.0
    for uid, vectors in enrolled.items():
        for v in vectors:
            v = np.asarray(v, dtype=np.float64).ravel()
            score = float(e @ (v / (np.linalg.norm(v) or 1.0)))
            if score > best_score:
                best, best_score = uid, score
    return (best, best_score) if best_score >= threshold else ("unknown", best_score)


def load_enrolled(folder=ENROLLED_DIR):
    return {p.stem: list(np.load(p)) for p in sorted(Path(folder).glob("U*.npy"))}


class FaceStage:
    name = "face"

    def __init__(self, detector, embedder, demographics, enrolled, threshold=SFACE_THRESHOLD,
                 stable_s=1.0, lost_s=3.0, every=2):
        self.detector, self.embedder, self.demographics = detector, embedder, demographics
        self.enrolled, self.threshold = enrolled, threshold
        self.stable_s, self.lost_s, self.every = stable_s, lost_s, every
        self._frame = 0
        self._faces = []
        self._candidate, self._since = None, None
        self._announced = None
        self._last_seen = None

    def process(self, frame, now, shared):
        out = []
        if self._frame % self.every == 0:
            faces = sorted(self.detector(frame), key=lambda f: f.area, reverse=True)
            if faces:
                top = faces[0]
                top.user_id, top.score = match(self.embedder(frame, top), self.enrolled, self.threshold)
                self._last_seen = now
                if top.user_id != self._candidate:
                    self._candidate, self._since = top.user_id, now
                if now - self._since >= self.stable_s and self._candidate != self._announced:
                    self._announced = self._candidate
                    known = top.user_id != "unknown"
                    gender, band = (None, None) if known else self.demographics(frame, top)
                    out.append(("face_identified", {"user_id": top.user_id, "score": round(top.score, 3),
                                                    "gender": gender, "age_band": band, "estimated": not known}))
            self._faces = faces
        self._frame += 1
        if self._announced and self._last_seen is not None and now - self._last_seen >= self.lost_s:
            out.append(("face_lost", {"user_id": self._announced}))
            self._announced = self._candidate = self._since = None
            self._faces = []
        shared["faces"] = self._faces
        return out

    def draw(self, frame, shared, mirror=False):
        import cv2
        for f in shared.get("faces", [])[:1]:
            x, y, w, h = map(int, f.bbox)
            if mirror:
                x = frame.shape[1] - x - w
            label = f"{f.user_id} {f.score:.2f}" if f.user_id else "face"
            cv2.rectangle(frame, (x, y), (x + w, y + h), (255, 92, 124), 2)
            cv2.putText(frame, label, (x, max(14, y - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 92, 124), 2, cv2.LINE_AA)


# ---- real models (OpenCV) ----------------------------------------------------------
class YuNetDetector:
    def __init__(self, model_path, score_threshold=0.8):
        import cv2
        self.det = cv2.FaceDetectorYN.create(str(model_path), "", (320, 320), score_threshold)

    def __call__(self, frame):
        h, w = frame.shape[:2]
        self.det.setInputSize((w, h))
        _, rows = self.det.detect(frame)
        faces = []
        for row in rows if rows is not None else []:
            x, y, bw, bh = (int(v) for v in row[:4])
            x0, y0 = max(0, x), max(0, y)
            crop = frame[y0:y0 + bh, x0:x0 + bw]
            faces.append(FaceBox((x0, y0, bw, bh), row, crop=crop if crop.size else None))
        return faces


class SFaceEmbedder:
    def __init__(self, model_path):
        import cv2
        self.rec = cv2.FaceRecognizerSF.create(str(model_path), "")

    def __call__(self, frame, face):
        aligned = self.rec.alignCrop(frame, face.row)
        return self.rec.feature(aligned).ravel()


class AgeGender:
    """Levi & Hassner (2015) age and gender CNNs, as published for OpenCV's dnn module."""

    MEAN = (78.4263377603, 87.7689143744, 114.895847746)

    def __init__(self, models_dir):
        import cv2
        d = Path(models_dir)
        self.age = cv2.dnn.readNet(str(d / "age_net.caffemodel"), str(d / "age_deploy.prototxt"))
        self.gender = cv2.dnn.readNet(str(d / "gender_net.caffemodel"), str(d / "gender_deploy.prototxt"))

    def __call__(self, frame, face):
        import cv2
        if face.crop is None:
            return None, None
        x, y, w, h = face.bbox
        pad = int(0.2 * max(w, h))
        crop = frame[max(0, y - pad):y + h + pad, max(0, x - pad):x + w + pad]
        blob = cv2.dnn.blobFromImage(crop, 1.0, (227, 227), self.MEAN, swapRB=False)
        self.gender.setInput(blob)
        gender = ("male", "female")[int(np.argmax(self.gender.forward()))]
        self.age.setInput(blob)
        return gender, age_band_of(AGE_BUCKETS[int(np.argmax(self.age.forward()))])


def build(models_dir, enrolled_dir=ENROLLED_DIR):
    d = Path(models_dir)
    return FaceStage(YuNetDetector(d / "face_detection_yunet_2023mar.onnx"),
                     SFaceEmbedder(d / "face_recognition_sface_2021dec.onnx"),
                     AgeGender(d), load_enrolled(enrolled_dir))
