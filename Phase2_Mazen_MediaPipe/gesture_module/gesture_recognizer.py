"""DollarPy gesture classification for Maestro.

Two parts:
  * GestureSegmenter - decides when a gesture starts and ends, from the wrist
    position the skeleton tracker gives us every frame.
  * GestureClassifier - matches a finished wrist path against templates with
    DollarPy ($P point-cloud recognizer) and returns the gesture name.

Nothing in this file touches the camera, so it can be tested offline
(see test_recognizer.py).
"""
import json
import math
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path

from dollarpy import Point, Recognizer, Template

import templates as builtin_templates

# The gesture vocabulary agreed in gestures.md. Keep the two in sync.
GESTURES = [
    "swipe_left",
    "swipe_right",
    "swipe_up",
    "swipe_down",
    "circle",
    "check",
    "z",
]

# $P matches point clouds, so it cannot tell which way a line was drawn
# (a left swipe and a right swipe are the same cloud). We let DollarPy decide
# "horizontal line" vs "vertical line" and take the direction from the motion.
HORIZONTAL = {"swipe_left", "swipe_right"}
VERTICAL = {"swipe_up", "swipe_down"}


@dataclass
class SegmenterConfig:
    # Distances are in shoulder widths, speeds in shoulder widths per second,
    # so the same settings work whether the user sits close or far away.
    zone_below_shoulders: float = 0.8   # wrist must be above this line to gesture
    exit_margin: float = 0.4            # going this far below the line cancels a gesture
    arm_time: float = 0.25              # hold still this long before a gesture
    still_speed: float = 0.7            # slower than this counts as "still"
    start_speed: float = 1.6            # faster than this starts recording
    stop_time: float = 0.2              # still this long ends the gesture
    min_path: float = 1.0               # shorter paths are ignored (jitter, small moves)
    min_duration: float = 0.15
    max_duration: float = 3.0
    speed_smoothing: float = 0.5        # EMA factor for the wrist speed
    preroll: int = 3                    # samples kept from before the start


@dataclass
class Stroke:
    points: list            # [(x, y), ...] in pixels, mirrored like the preview
    duration: float         # seconds
    scale: float            # shoulder width in pixels while the stroke was drawn


class GestureSegmenter:
    """Turns per-frame wrist positions into finished strokes.

    States:
      out       - wrist not visible or below the gesture zone
      arming    - wrist in the zone, waiting for it to be held still
      ready     - armed; the next fast movement starts a gesture
      recording - collecting the wrist path

    The "hold still first" rule stops the arm being raised or lowered from
    counting as a swipe, and leaving the zone during a gesture cancels it.
    """

    def __init__(self, config=None):
        self.cfg = config or SegmenterConfig()
        self.state = "out"
        self.points = []
        self.trail = deque(maxlen=self.cfg.preroll)
        self._prev = None          # (t, x, y)
        self._speed = 0.0
        self._still_since = None
        self._start_t = None
        self._scales = []

    def reset(self, state="out"):
        self.state = state
        self.points = []
        self._scales = []
        self._still_since = None
        self._start_t = None

    def update(self, t, wrist, shoulder_mid=None, shoulder_width=None):
        """Feed one frame. wrist=None means the wrist is not visible.

        Returns a Stroke when a gesture has just finished, otherwise None.
        """
        if wrist is None or not shoulder_width:
            self._prev = None
            self._speed = 0.0
            self.trail.clear()
            self.reset("out")
            return None

        x, y = wrist
        sw = shoulder_width
        zone_y = shoulder_mid[1] + self.cfg.zone_below_shoulders * sw

        if self._prev is not None and t > self._prev[0]:
            dt = t - self._prev[0]
            raw = math.hypot(x - self._prev[1], y - self._prev[2]) / dt / sw
            a = self.cfg.speed_smoothing
            self._speed = a * raw + (1 - a) * self._speed
        self._prev = (t, x, y)
        still = self._speed < self.cfg.still_speed

        if self.state == "out":
            if y < zone_y:
                self.reset("arming")
            else:
                return None

        if self.state == "arming":
            if y > zone_y:
                self.reset("out")
            elif not still:
                self._still_since = None
            else:
                self._still_since = self._still_since or t
                if t - self._still_since >= self.cfg.arm_time:
                    self.reset("ready")

        elif self.state == "ready":
            if y > zone_y:
                self.reset("out")
            elif self._speed > self.cfg.start_speed:
                self.state = "recording"
                self._start_t = self.trail[0][0] if self.trail else t
                self.points = [(px, py) for _, px, py in self.trail]
                self._scales = [sw]

        elif self.state == "recording":
            self.points.append((x, y))
            self._scales.append(sw)
            if y > zone_y + self.cfg.exit_margin * sw:
                # Hand dropped out of the zone: the user is lowering the arm.
                self.reset("out")
                return None
            if t - self._start_t > self.cfg.max_duration:
                self.reset("arming")
                return None
            if still:
                self._still_since = self._still_since or t
                if t - self._still_since >= self.cfg.stop_time:
                    return self._finish(t)
            else:
                self._still_since = None

        self.trail.append((t, x, y))
        return None

    def _finish(self, t):
        points = self._trim_tail(self.points)
        duration = t - self._start_t
        scale = sum(self._scales) / len(self._scales)
        self.reset("arming")
        self.trail.clear()
        if duration < self.cfg.min_duration:
            return None
        if path_length(points) / scale < self.cfg.min_path:
            return None
        return Stroke(points, duration, scale)

    @staticmethod
    def _trim_tail(points, eps=2.0):
        # Drop the still samples at the end so the path ends where the motion did.
        end = len(points)
        while end > 2 and math.dist(points[end - 1], points[end - 2]) < eps:
            end -= 1
        return points[:end]


def path_length(points):
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))


@dataclass
class GestureMatch:
    name: str
    score: float            # DollarPy score, 1 = perfect match
    runner_up: str = None
    runner_up_score: float = 0.0
    accepted: bool = True


class CachedRecognizer(Recognizer):
    """dollarpy.Recognizer that normalises each template once.

    The stock recognize() re-normalises every template on every call, and its
    _resample() inserts points into the list it is given, so the stored
    templates grow each time. Here we normalise copies once, up front.
    """

    def __init__(self, templates, n=32):
        super().__init__(templates)
        self.n = n
        self.normalized = [(t.name, self._prepare(t)) for t in templates]

    def _prepare(self, points):
        pts = self._normalize(list(points), self.n)[: self.n]
        while len(pts) < self.n:          # float rounding can leave us one short
            pts.append(pts[-1])
        return pts

    def rank(self, points):
        """Return [(score, name), ...] best first, with the best score per gesture."""
        candidate = self._prepare(points)
        best = {}
        for name, template in self.normalized:
            d = self._greedy_cloud_match(candidate, template, self.n)
            best[name] = min(d, best.get(name, float("inf")))
        return sorted(((max((2 - d) / 2, 0.0), name) for name, d in best.items()), reverse=True)


class GestureClassifier:
    def __init__(self, template_dir=None, min_score=0.40, use_builtin=True, n=32):
        self.min_score = min_score
        self.templates = []
        if use_builtin:
            self.templates += builtin_templates.builtin()
        if template_dir:
            self.templates += load_recorded(template_dir)
        if not self.templates:
            raise ValueError("No gesture templates loaded")
        self._recognizer = CachedRecognizer(self.templates, n)

    def classify(self, stroke):
        points = stroke.points if isinstance(stroke, Stroke) else stroke
        if len(points) < 3 or path_length(points) == 0:
            return None
        ranked = self._recognizer.rank(to_dollar_points(points))
        score, name = ranked[0]
        name = _fix_direction(name, points)
        runner_score, runner = ranked[1] if len(ranked) > 1 else (0.0, None)
        return GestureMatch(name, score, runner, runner_score, score >= self.min_score)


def _fix_direction(name, points):
    dx = points[-1][0] - points[0][0]
    dy = points[-1][1] - points[0][1]   # image y grows downwards
    if name in HORIZONTAL:
        return "swipe_right" if dx > 0 else "swipe_left"
    if name in VERTICAL:
        return "swipe_down" if dy > 0 else "swipe_up"
    return name


def to_dollar_points(points, stroke_id=1):
    # dollarpy's _scale() assumes non-negative coordinates, so shift everything
    # to start at (1, 1). $P normalises position and size anyway.
    min_x = min(p[0] for p in points)
    min_y = min(p[1] for p in points)
    return [Point(x - min_x + 1, y - min_y + 1, stroke_id) for x, y in points]


def load_recorded(template_dir):
    """Load templates saved by record_templates.py (one JSON file per sample)."""
    loaded = []
    for path in sorted(Path(template_dir).glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if data["name"] not in GESTURES:
            continue
        loaded.append(Template(data["name"], to_dollar_points(data["points"])))
    return loaded


def save_recorded(template_dir, name, stroke):
    folder = Path(template_dir)
    folder.mkdir(parents=True, exist_ok=True)
    index = len(list(folder.glob(f"{name}_*.json"))) + 1
    path = folder / f"{name}_{index:02d}.json"
    path.write_text(json.dumps({
        "name": name,
        "duration": round(stroke.duration, 3),
        "points": [[round(x, 1), round(y, 1)] for x, y in stroke.points],
    }), encoding="utf-8")
    return path
