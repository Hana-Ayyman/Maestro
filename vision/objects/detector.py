"""Object detection and tracking with YOLO (Phase IV rubric item *Object Detection & Tracking
using YOLO*), plus $1 on each tracked object's path (*Action Recognition using $1 for
Objects*).

YOLO11n (Ultralytics) detects cups, bottles and phones; ByteTrack keeps the same track id
on the same object from frame to frame. The stage sends:
    object_detected {label, track_id, bbox, conf}   when a new track appears
    object_lost     {label, track_id}               1 s after it was last seen
    object_gesture  {label, track_id, gesture, score}  a shape drawn with the object ($1)
and writes shared["objects"] for the AR stage.
"""
from dataclasses import dataclass

from vision.dollar.one_dollar import classify_stroke

from .trajectories import TrajectoryRecorder

LABELS = ("cup", "bottle", "cell phone")
COCO_IDS = {"bottle": 39, "cup": 41, "cell phone": 67}


@dataclass
class Detection:
    track_id: int
    label: str
    bbox: tuple            # x, y, w, h in pixels
    conf: float

    @property
    def center(self):
        x, y, w, h = self.bbox
        return (x + w / 2, y + h / 2)


class YoloTracker:
    """frame -> [Detection], tracked with ByteTrack. CPU is fine for YOLO11n at 640 px."""

    def __init__(self, model_path, conf=0.25, imgsz=640, device=None):
        from ultralytics import YOLO
        self.model = YOLO(model_path)
        self.conf, self.imgsz, self.device = conf, imgsz, device
        self.classes = list(COCO_IDS.values())

    def __call__(self, frame):
        r = self.model.track(frame, persist=True, tracker="bytetrack.yaml", classes=self.classes,
                             conf=self.conf, imgsz=self.imgsz, device=self.device, verbose=False)[0]
        if r.boxes is None or r.boxes.id is None:
            return []
        out = []
        for (x1, y1, x2, y2), cls, conf, tid in zip(r.boxes.xyxy.tolist(), r.boxes.cls.tolist(),
                                                    r.boxes.conf.tolist(), r.boxes.id.tolist()):
            out.append(Detection(int(tid), r.names[int(cls)], (int(x1), int(y1), int(x2 - x1), int(y2 - y1)),
                                 round(float(conf), 3)))
        return out


class ObjectStage:
    name = "objects"

    def __init__(self, detector, every=2, lost_s=1.0, labels=LABELS, recorder=None, min_score=0.80):
        self.detector, self.every, self.lost_s, self.labels = detector, every, lost_s, set(labels)
        self.recorder = recorder or TrajectoryRecorder()
        self.min_score = min_score
        self._frame = 0
        self._current = []
        self._seen = {}            # track_id -> (Detection, last seen time)

    def process(self, frame, now, shared):
        out = []
        if self._frame % self.every == 0:
            self._current = [d for d in self.detector(frame) if d.label in self.labels]
            for d in self._current:
                if d.track_id not in self._seen:
                    out.append(("object_detected", {"label": d.label, "track_id": d.track_id,
                                                    "bbox": list(d.bbox), "conf": d.conf}))
                self._seen[d.track_id] = (d, now)
                stroke = self.recorder.push(d.track_id, d.center, now)
                if stroke:
                    match = classify_stroke(stroke, self.min_score)
                    if match:
                        out.append(("object_gesture", {"label": d.label, "track_id": d.track_id,
                                                       "gesture": match[0], "score": round(match[1], 3)}))
        self._frame += 1
        for tid, (d, seen) in list(self._seen.items()):
            if now - seen >= self.lost_s:
                del self._seen[tid]
                self.recorder.forget(tid)
                out.append(("object_lost", {"label": d.label, "track_id": tid}))
        shared["objects"] = list(self._current)
        return out

    def draw(self, frame, shared, mirror=False):
        import cv2
        for d in shared.get("objects", []):
            x, y, w, h = d.bbox
            if mirror:
                x = frame.shape[1] - x - w
            cv2.rectangle(frame, (x, y), (x + w, y + h), (151, 220, 61), 2)
            cv2.putText(frame, f"{d.label} #{d.track_id}", (x, max(14, y - 6)), cv2.FONT_HERSHEY_SIMPLEX,
                        0.55, (151, 220, 61), 2, cv2.LINE_AA)
