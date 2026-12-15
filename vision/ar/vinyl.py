"""AR object (Phase IV rubric item *Display AR Object*): a 3D vinyl record floating above
the tracked cup or bottle (YOLO + ByteTrack, so it stays on the same object), or above the
user's hand when no object is in view. It spins at 33⅓ rpm while music plays, stops when
paused, and shows the current song on its label (from the web app's ui_state).

The record is a real 3D mesh (rim, grooves, label) projected with a pinhole camera
(cv2.projectPoints, fx = fy = image width). Its distance is estimated from the anchor's
width in pixels (the record is assumed as wide as the object, 12 cm), so it grows when the
object comes closer. It is drawn on the preview the gesture module streams to the web
app's tracking card (http://127.0.0.1:8766/stream).
"""
import math

import cv2
import numpy as np

DISC_M = 0.12                   # record diameter in metres (= assumed object width)
TILT_DEG = 60.0                 # disc tilted back so the camera sees it as an ellipse
RPM_DEG_PER_S = 33.333 * 360 / 60
BLACK, GROOVE, SHINE = (24, 22, 26), (58, 55, 62), (140, 135, 150)
LABEL_BGR = (255, 92, 124)      # the Maestro gesture purple #7C5CFF, in BGR


class VinylMesh:
    def __init__(self, segments=48):
        r = DISC_M / 2
        a = np.linspace(0, 2 * math.pi, segments, endpoint=False)
        ring = lambda k: np.stack([k * r * np.cos(a), k * r * np.sin(a), np.zeros_like(a)], axis=1)
        self.rim = ring(1.0)
        self.grooves = [ring(k) for k in (0.88, 0.76, 0.64, 0.52)]
        self.label = ring(0.36)
        self.hole = ring(0.04)


_MESH = VinylMesh()


def _pose(points, angle_deg):
    """Spin about the disc's own axis, then tilt it back towards the camera."""
    s = math.radians(angle_deg)
    spin = np.array([[math.cos(s), -math.sin(s), 0], [math.sin(s), math.cos(s), 0], [0, 0, 1]])
    t = math.radians(TILT_DEG)
    tilt = np.array([[1, 0, 0], [0, math.cos(t), -math.sin(t)], [0, math.sin(t), math.cos(t)]])
    return points @ spin.T @ tilt.T


def _camera(shape):
    h, w = shape[:2]
    return np.array([[w, 0, w / 2], [0, w, h / 2], [0, 0, 1]], dtype=np.float64)


def _place(anchor_px, anchor_width_px, shape):
    """3D centre of the disc: on the ray through the anchor, lifted so it floats above it."""
    K = _camera(shape)
    fx = K[0, 0]
    z = fx * DISC_M / max(anchor_width_px, 1.0)
    u, v = anchor_px
    x = (u - K[0, 2]) * z / fx
    y = (v - K[1, 2]) * z / fx
    lift = DISC_M / 2 * math.cos(math.radians(TILT_DEG)) + 0.01      # half the ellipse + 1 cm
    return np.array([x, y - lift, z]), K


def _project(points3d, centre, K):
    pts, _ = cv2.projectPoints((points3d + centre).astype(np.float64), np.zeros(3), np.zeros(3), K, None)
    return pts.reshape(-1, 2)


def project_disc(anchor_px, anchor_width_px, angle_deg, shape):
    """Projected rim points (N, 2) of the record for this anchor."""
    centre, K = _place(anchor_px, anchor_width_px, shape)
    return _project(_pose(_MESH.rim, angle_deg), centre, K)


def _text_card(title, artist, size=160):
    card = np.zeros((size, size, 3), np.uint8)
    for text, y, scale in ((title[:14], size // 2 - 6, 0.62), (artist[:16], size // 2 + 22, 0.48)):
        (tw, _), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, scale, 2)
        cv2.putText(card, text, ((size - tw) // 2, y), cv2.FONT_HERSHEY_SIMPLEX, scale, (255, 255, 255), 2, cv2.LINE_AA)
    return card


def render(img, anchor_px, anchor_width_px, angle_deg, title, artist):
    """Draw the record onto img (BGR, in place)."""
    centre, K = _place(anchor_px, anchor_width_px, img.shape)
    proj = lambda pts: _project(_pose(pts, angle_deg), centre, K).astype(np.int32)
    rim = proj(_MESH.rim)
    shadow = rim + np.array([4, 6])
    overlay = img.copy()
    cv2.fillPoly(overlay, [shadow], (0, 0, 0), cv2.LINE_AA)
    cv2.addWeighted(overlay, 0.35, img, 0.65, 0, img)
    cv2.fillPoly(img, [rim], BLACK, cv2.LINE_AA)
    for g in _MESH.grooves:
        cv2.polylines(img, [proj(g)], True, GROOVE, 1, cv2.LINE_AA)
    # a highlight sweep that turns with the record, so the spin is visible
    sweep = proj(np.array([[0, 0, 0], [_MESH.rim[0][0], _MESH.rim[0][1], 0]]) * 0.95)
    cv2.line(img, tuple(sweep[0]), tuple(sweep[1]), SHINE, 2, cv2.LINE_AA)
    label = proj(_MESH.label)
    cv2.fillPoly(img, [label], LABEL_BGR, cv2.LINE_AA)
    # song text warped onto the label (it turns with the record)
    card = _text_card(title, artist)
    s = card.shape[0]
    r = DISC_M / 2 * 0.36 * 0.7
    corners3d = np.array([[-r, -r, 0], [r, -r, 0], [r, r, 0], [-r, r, 0]])
    quad = _project(_pose(corners3d, angle_deg), centre, K).astype(np.float32)
    H = cv2.getPerspectiveTransform(np.float32([[0, 0], [s, 0], [s, s], [0, s]]), quad)
    warped = cv2.warpPerspective(card, H, (img.shape[1], img.shape[0]))
    mask = warped.max(axis=2) > 60
    img[mask] = warped[mask]
    cv2.fillPoly(img, [proj(_MESH.hole)], BLACK, cv2.LINE_AA)
    cv2.polylines(img, [rim], True, (90, 86, 96), 2, cv2.LINE_AA)


class ArStage:
    name = "ar"

    def __init__(self):
        self.track = None
        self.angle = 0.0
        self._last_t = None
        self._anchor = None

    def on_message(self, msg):
        if msg.get("type") == "ui_state":
            self.track = (msg.get("data") or {}).get("track") or None
        return []

    def update_angle(self, now):
        if self._last_t is not None and self.track and self.track.get("playing"):
            self.angle = (self.angle + RPM_DEG_PER_S * (now - self._last_t)) % 360
        self._last_t = now

    def anchor(self, shared):
        """((x, y) top-centre of the anchor, width in px) or None. Objects first, then the hand."""
        for o in shared.get("objects") or []:
            if o.label in ("cup", "bottle"):
                x, y, w, _ = o.bbox
                return (int(x + w / 2), int(y)), w
        hand = shared.get("hand_px")
        if hand:
            xs = [p[0] for p in hand]
            ys = [p[1] for p in hand]
            return (int(hand[9][0]), int(min(ys))), max(xs) - min(xs)
        return None

    def process(self, frame, now, shared):
        self.update_angle(now)
        self._anchor = self.anchor(shared)
        return []

    def draw(self, frame, shared, mirror=False):
        if not self._anchor:
            return
        track = self.track or {"title": "Maestro", "artist": "nothing playing"}   # still record, no song
        (x, y), w = self._anchor
        if mirror:
            x = frame.shape[1] - x
        render(frame, (x, y), w, self.angle, track.get("title", ""), track.get("artist", ""))
