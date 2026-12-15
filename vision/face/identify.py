"""Face identification (Phase IV rubric item *Capture user ID using Face Identification*).

OpenCV's YuNet finds faces; SFace turns the largest one into a 128-d embedding, which is
compared (cosine similarity) with the embeddings enrolled for U1-U5 (vision/face/enroll.py).
At or above 0.363 (SFace's published threshold) it is that user; below, "unknown", and
the Levi-Hassner models estimate gender and age band for the guest theme (context-rules R11, R15).

Sends face_identified {user_id, score, gender, age_band, estimated} once the identity has
been stable for 1 s, again when it changes, and face_lost {user_id} after 3 s without a face.
Writes shared["faces"] (largest first, with a crop for the emotion stage).

Enrollment from the web app (its Set up screen), over the socket like gaze calibration:
`enrollment` {phase: "start", user_id} takes ENROLL_COUNT embeddings of the face in front of
the camera, one every ENROLL_GAP_S, answering {phase: "progress", taken, count} and then
{phase: "result", ok, enrolled}. Also: "cancel", "remove" {user_id}, and "status", answered
with {phase: "status", enrolled: [user ids]}.
"""
import re
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

SFACE_THRESHOLD = 0.363
ENROLL_COUNT = 5
ENROLL_GAP_S = 0.6            # between photos, so the head moves a little
ENROLL_TIMEOUT_S = 10.0       # this long without a face ends the enrollment
USER_ID = re.compile(r"U\d+")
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
                 stable_s=1.0, lost_s=3.0, every=2, enrolled_dir=None):
        self.detector, self.embedder, self.demographics = detector, embedder, demographics
        self.enrolled, self.threshold = enrolled, threshold
        self.stable_s, self.lost_s, self.every = stable_s, lost_s, every
        self.enrolled_dir = enrolled_dir    # where enrollments from the web app are saved; None = memory only
        self._frame = 0
        self._faces = []
        self._candidate, self._since = None, None
        self._announced = None
        self._last_seen = None
        self._enroll = None                 # {"user_id", "vectors", "last"} while enrolling

    # -- enrollment from the web app (runs on the socket thread) ----------------------
    def on_message(self, msg):
        if msg.get("type") != "enrollment":
            return []
        data = msg.get("data") or {}
        phase, uid = data.get("phase"), data.get("user_id")
        if phase == "status":
            return [self._status()]
        if phase == "cancel":
            self._enroll = None
            return []
        if phase not in ("start", "remove") or not isinstance(uid, str) or not USER_ID.fullmatch(uid):
            return []
        if phase == "start":
            self._enroll = {"user_id": uid, "vectors": [], "last": None}
            return [("enrollment", {"phase": "progress", "user_id": uid, "taken": 0, "count": ENROLL_COUNT})]
        self.enrolled.pop(uid, None)
        if self.enrolled_dir:
            (Path(self.enrolled_dir) / f"{uid}.npy").unlink(missing_ok=True)
        self._announced = self._candidate = self._since = None      # identify again without them
        return [self._status()]

    def _status(self):
        return ("enrollment", {"phase": "status", "enrolled": sorted(self.enrolled)})

    def _enroll_step(self, embedding, now):
        e = self._enroll
        if e is None:
            return []
        if e["last"] is None:
            e["last"] = now
        uid = e["user_id"]
        if embedding is None or now - e["last"] < ENROLL_GAP_S:
            if now - e["last"] < ENROLL_TIMEOUT_S:
                return []
            self._enroll = None
            return [("enrollment", {"phase": "result", "ok": False, "user_id": uid, "reason": "no_face",
                                    "enrolled": sorted(self.enrolled)})]
        e["vectors"].append(embedding)
        e["last"] = now
        out = [("enrollment", {"phase": "progress", "user_id": uid, "taken": len(e["vectors"]), "count": ENROLL_COUNT})]
        if len(e["vectors"]) < ENROLL_COUNT:
            return out
        self._enroll = None
        self.enrolled[uid] = e["vectors"]
        if self.enrolled_dir:
            Path(self.enrolled_dir).mkdir(parents=True, exist_ok=True)
            np.save(Path(self.enrolled_dir) / f"{uid}.npy", np.array(e["vectors"]))
        self._announced = self._candidate = self._since = None      # identify again, now as this user
        return out + [("enrollment", {"phase": "result", "ok": True, "user_id": uid, "enrolled": sorted(self.enrolled)})]

    def process(self, frame, now, shared):
        out = []
        if self._frame % self.every == 0:
            faces = sorted(self.detector(frame), key=lambda f: f.area, reverse=True)
            embedding = None
            if faces:
                top = faces[0]
                embedding = self.embedder(frame, top)
                top.user_id, top.score = match(embedding, self.enrolled, self.threshold)
                self._last_seen = now
                if top.user_id != self._candidate:
                    self._candidate, self._since = top.user_id, now
                if now - self._since >= self.stable_s and self._candidate != self._announced:
                    self._announced = self._candidate
                    known = top.user_id != "unknown"
                    gender, band = (None, None) if known else self.demographics(frame, top)
                    out.append(("face_identified", {"user_id": top.user_id, "score": round(top.score, 3),
                                                    "gender": gender, "age_band": band, "estimated": not known}))
            out += self._enroll_step(embedding, now)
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
                     AgeGender(d), load_enrolled(enrolled_dir), enrolled_dir=enrolled_dir)
