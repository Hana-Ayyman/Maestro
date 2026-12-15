import math
from pathlib import Path

import pytest

from vision.objects.detector import Detection, ObjectStage
from vision.objects.trajectories import TrajectoryRecorder

MODELS = Path(__file__).resolve().parent.parent / "models"


class FakeDetector:
    """Returns the scripted detections for each call."""

    def __init__(self, script):
        self.script = list(script)

    def __call__(self, frame):
        return self.script.pop(0) if self.script else []


def det(tid, label="cup", x=100, y=100, w=60, h=80, conf=0.8):
    return Detection(tid, label, (x, y, w, h), conf)


def run(stage, frames, dt=1 / 30, t0=0.0):
    sent = []
    for i in range(frames):
        sent += stage.process(None, t0 + i * dt, {})
    return sent


def test_object_detected_once_per_track():
    stage = ObjectStage(FakeDetector([[det(4)]] * 10), every=1)
    sent = run(stage, 10)
    found = [m for m in sent if m[0] == "object_detected"]
    assert len(found) == 1
    assert found[0][1] == {"label": "cup", "track_id": 4, "bbox": [100, 100, 60, 80], "conf": 0.8}


def test_ignores_other_classes():
    stage = ObjectStage(FakeDetector([[det(1, "person")]] * 5), every=1)
    assert run(stage, 5) == []


def test_object_lost_after_grace():
    script = [[det(4)]] * 5 + [[]] * 40
    stage = ObjectStage(FakeDetector(script), every=1, lost_s=1.0)
    sent = run(stage, 45)
    lost = [m for m in sent if m[0] == "object_lost"]
    assert lost == [("object_lost", {"label": "cup", "track_id": 4})]
    # not before 1 s of absence
    stage2 = ObjectStage(FakeDetector([[det(4)]] * 5 + [[]] * 20), every=1, lost_s=1.0)
    assert not [m for m in run(stage2, 25) if m[0] == "object_lost"]


def test_shared_objects_written():
    stage = ObjectStage(FakeDetector([[det(4), det(7, "bottle", x=300)]]), every=1)
    shared = {}
    stage.process(None, 0.0, shared)
    assert sorted((o.track_id, o.label) for o in shared["objects"]) == [(4, "cup"), (7, "bottle")]
    assert shared["objects"][0].center == (130.0, 140.0)


def test_detector_runs_every_n_frames():
    calls = []

    def detector(frame):
        calls.append(1)
        return [det(4)]

    stage = ObjectStage(detector, every=2)
    run(stage, 10)
    assert len(calls) == 5


def circle_path(cx=300, cy=200, r=90, n=40):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]


def test_trajectory_circle_returns_stroke():
    rec = TrajectoryRecorder(still_s=0.4)
    t = 0.0
    for _ in range(10):                       # resting
        assert rec.push(4, (300 + 90, 200), t) is None
        t += 1 / 30
    stroke = None
    for p in circle_path():                   # drawing
        stroke = rec.push(4, p, t) or stroke
        t += 1 / 30
    for _ in range(20):                       # stops: the stroke ends
        stroke = rec.push(4, (300 + 90, 200), t) or stroke
        t += 1 / 30
    assert stroke is not None and len(stroke) >= 20


def test_small_jitter_is_not_a_stroke():
    rec = TrajectoryRecorder(still_s=0.4)
    t, out = 0.0, None
    for i in range(90):
        out = rec.push(4, (300 + (i % 3), 200 + (i % 2)), t) or out
        t += 1 / 30
    assert out is None


def test_object_gesture_emitted_for_circle():
    script = [[det(2, "bottle", x=int(x) - 30, y=int(y) - 40)] for x, y in
              [(390, 200)] * 10 + circle_path() + [(390, 200)] * 20]
    stage = ObjectStage(FakeDetector(script), every=1)
    sent = run(stage, len(script))
    g = [m for m in sent if m[0] == "object_gesture"]
    assert g and g[0][1]["gesture"] == "circle" and g[0][1]["label"] == "bottle" and g[0][1]["track_id"] == 2


@pytest.mark.skipif(not (MODELS / "yolo11n.pt").exists() or not (MODELS / "test_kitchen.jpg").exists(),
                    reason="run scripts/get_models.py first")
def test_yolo_detects_cup_or_bottle_in_kitchen_photo():
    import cv2
    from vision.objects.detector import YoloTracker
    img = cv2.imread(str(MODELS / "test_kitchen.jpg"))
    found = YoloTracker(str(MODELS / "yolo11n.pt"))(img)
    assert {d.label for d in found} & {"cup", "bottle"}
    assert all(d.track_id is not None for d in found)


@pytest.mark.skipif(not (MODELS / "yolo11n.pt").exists() or not (MODELS / "test_kitchen.jpg").exists(),
                    reason="run scripts/get_models.py first")
def test_track_ids_stable_across_shifted_frames():
    import cv2
    import numpy as np
    from vision.objects.detector import YoloTracker
    img = cv2.imread(str(MODELS / "test_kitchen.jpg"))
    tracker = YoloTracker(str(MODELS / "yolo11n.pt"))
    ids = []
    for dx in range(0, 20, 4):                 # an object sliding a few pixels per frame
        shifted = np.roll(img, dx, axis=1)
        ids.append({d.track_id for d in tracker(shifted) if d.label in ("cup", "bottle")})
    # No id switching: every later id was there in the first frame, and one object keeps its id throughout.
    assert ids[0] and all(later <= ids[0] for later in ids[1:])
    assert set.intersection(*ids)


if __name__ == "__main__":
    import sys
    import pytest
    sys.exit(pytest.main([__file__, "-q"]))
