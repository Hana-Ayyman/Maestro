"""Gaze tracking (Phase IV rubric item *Gaze Tracking Heatmap & Adaptive interface*).

MediaPipe Face Mesh (refine_landmarks=True adds the 10 iris points) gives where each iris
sits between the eye corners and lids: the gaze features (the head's turn, tilt and position
are measured too, but the calibration does not fit them, see calibration.py). After the 9-point calibration (the web app's /calibrate page
drives it with `calibration` messages) every frame's features are mapped to stage pixels,
smoothed with a One Euro filter and sent as gaze_point {x, y, conf} at 15 Hz. The web app
draws the heatmap and adapts (rule R14): the item you look at grows, a 0.8 s dwell moves the
highlight, and Home's quick picks are ordered by attention.

No calibration -> no gaze points (and the web app shows "Calibrate gaze").
"""
from pathlib import Path

import numpy as np

from .calibration import STAGE_H, STAGE_W, GazeCalibration
from .one_euro import OneEuro

CALIB_DIR = Path(__file__).resolve().parent / "calib"
SKIP_AFTER_POINT_S = 0.3        # the eyes need a moment to reach a new dot

# MediaPipe Face Mesh indices (refine_landmarks=True)
LEFT_IRIS, RIGHT_IRIS = range(468, 473), range(473, 478)
LEFT_EYE = (33, 133, 159, 145)        # outer corner, inner corner, upper lid, lower lid
RIGHT_EYE = (362, 263, 386, 374)
NOSE, LEFT_CHEEK, RIGHT_CHEEK, FOREHEAD, CHIN = 1, 234, 454, 10, 152


def eye_features(lm):
    """lm: (478, 2+) normalized landmarks -> 8 gaze features."""
    lm = np.asarray(lm)[:, :2]

    def ratios(iris, eye):
        c = lm[list(iris)].mean(axis=0)
        outer, inner, top, bottom = (lm[i] for i in eye)
        h = (c[0] - outer[0]) / ((inner[0] - outer[0]) or 1e-6)
        v = (c[1] - top[1]) / ((bottom[1] - top[1]) or 1e-6)
        return h, v

    lh, lv = ratios(LEFT_IRIS, LEFT_EYE)
    rh, rv = ratios(RIGHT_IRIS, RIGHT_EYE)
    face_w = (lm[RIGHT_CHEEK][0] - lm[LEFT_CHEEK][0]) or 1e-6
    face_h = (lm[CHIN][1] - lm[FOREHEAD][1]) or 1e-6
    yaw = (lm[NOSE][0] - (lm[LEFT_CHEEK][0] + lm[RIGHT_CHEEK][0]) / 2) / face_w
    pitch = (lm[NOSE][1] - (lm[FOREHEAD][1] + lm[CHIN][1]) / 2) / face_h
    cx, cy = lm[NOSE]
    return np.array([lh, lv, rh, rv, yaw, pitch, cx, cy])


class FaceMeshFeatures:
    """frame -> gaze features, or None when no face. Runs MediaPipe Face Mesh with iris."""

    def __init__(self):
        import mediapipe as mp
        self.mesh = mp.solutions.face_mesh.FaceMesh(max_num_faces=1, refine_landmarks=True,
                                                    min_detection_confidence=0.5, min_tracking_confidence=0.5)

    def __call__(self, frame, shared):
        import cv2
        r = self.mesh.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        if not r.multi_face_landmarks:
            return None
        lm = [(p.x, p.y) for p in r.multi_face_landmarks[0].landmark]
        shared["face_mesh"] = lm
        return eye_features(lm)


class GazeStage:
    name = "gaze"

    def __init__(self, feature_fn, user_dir=CALIB_DIR, rate_hz=15.0):
        self.features, self.user_dir = feature_fn, user_dir
        self.period = 1.0 / rate_hz
        self.calibration = None
        self._collect, self._target, self._target_t = None, None, None
        self._user = None
        self._fx, self._fy = OneEuro(), OneEuro()
        self._last_sent = -1e9
        self.last_point = None

    # -- messages from the web app (/calibrate) and ui_state -------------------------
    def on_message(self, msg):
        data = msg.get("data") or {}
        if msg.get("type") == "ui_state":
            # An experiment signs in a shared profile, but the eyes are still the participant's.
            if not data.get("experiment"):
                self._load_user(data.get("user_id"))
            return []
        if msg.get("type") != "calibration":
            return []
        phase = data.get("phase")
        if phase == "start":
            self._collect, self._target = GazeCalibration(), None
            self._user = data.get("user_id") or self._user
        elif phase == "point" and self._collect is not None:
            self._target, self._target_t = (data["x"], data["y"]), None
        elif phase == "cancel":
            self._collect = self._target = None
        elif phase == "done" and self._collect is not None:
            cal, self._collect, self._target = self._collect, None, None
            if len(cal.samples) < 9:
                return [("calibration", {"phase": "result", "error_px": None, "ok": False})]
            error = cal.fit()
            self.calibration = cal
            if self.user_dir and self._user:
                cal.save(Path(self.user_dir) / f"{self._user}.json")
            return [("calibration", {"phase": "result", "error_px": round(error, 1), "ok": True})]
        return []

    def _load_user(self, uid):
        if not uid or uid == self._user:
            return
        self._user = uid
        path = Path(self.user_dir) / f"{uid}.json" if self.user_dir else None
        self.calibration = GazeCalibration.load(path) if path and path.exists() else None

    # -- per frame ---------------------------------------------------------------------
    def process(self, frame, now, shared):
        f = self.features(frame, shared)
        if f is None:
            return []
        if self._collect is not None:
            if self._target is not None:
                if self._target_t is None:
                    self._target_t = now
                if now - self._target_t >= SKIP_AFTER_POINT_S or SKIP_AFTER_POINT_S == 0:
                    self._collect.add(f, self._target)
            return []
        if self.calibration is None:
            return []
        x, y = self.calibration.predict(f)
        x, y = self._fx(x, now), self._fy(y, now)
        x, y = min(max(x, 0.0), STAGE_W), min(max(y, 0.0), STAGE_H)
        self.last_point = (x, y)
        if now - self._last_sent < self.period - 1e-6:
            return []
        self._last_sent = now
        return [("gaze_point", {"x": round(x), "y": round(y), "conf": 1.0})]

    def draw(self, frame, shared, mirror=False):
        import cv2
        lm = shared.get("face_mesh")
        if not lm:
            return
        h, w = frame.shape[:2]
        for i in list(LEFT_IRIS)[:1] + list(RIGHT_IRIS)[:1]:
            x = lm[i][0] * w
            cv2.circle(frame, (int(w - x if mirror else x), int(lm[i][1] * h)), 3, (151, 220, 61), -1)
