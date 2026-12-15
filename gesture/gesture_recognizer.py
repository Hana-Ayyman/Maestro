"""DollarPy gesture classification for Maestro.

Two parts:
  * GestureSegmenter - decides when a gesture starts and ends, from the point
    being tracked every frame (the index fingertip, see gesture_module.py).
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

import sys as _sys
_ROOT = str(Path(__file__).resolve().parent.parent)
if _ROOT not in _sys.path:
    _sys.path.insert(0, _ROOT)           # vision/ ($1 recognizer) lives at the repo root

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
    lost_grace: float = 0.25            # tracking may drop this long mid-gesture (fast moves blur)
    # Swipe-and-return: a straight stroke that turns back along itself ends at
    # its far point, so the hand going back to the middle is not part of it.
    return_back: float = 0.3            # moved back this fraction of the far distance
    return_off_line: float = 0.25       # ...while staying this close to the stroke's line
    return_straightness: float = 0.85   # the outward part must be this straight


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

    def update(self, t, wrist, shoulder_mid=None, shoulder_width=None, scale=None):
        """Feed one frame. wrist is the tracked point, None when it is not visible.

        Distances and speeds are measured in `scale` pixels (default: the
        shoulder width). The gesture zone needs the shoulders; without them
        there is no zone. Returns a Stroke when a gesture has just finished.
        """
        sw = scale or shoulder_width
        if wrist is None or not sw:
            if self.state == "recording" and self._prev and t - self._prev[0] < self.cfg.lost_grace:
                return None
            self._prev = None
            self._speed = 0.0
            self.trail.clear()
            self.reset("out")
            return None

        x, y = wrist
        if shoulder_mid is not None and shoulder_width:
            zone_y = shoulder_mid[1] + self.cfg.zone_below_shoulders * shoulder_width
            exit_y = zone_y + self.cfg.exit_margin * shoulder_width
        else:
            zone_y = exit_y = math.inf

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
            if y > exit_y:
                # Hand dropped out of the zone: the user is lowering the arm.
                self.reset("out")
                return None
            if t - self._start_t > self.cfg.max_duration:
                self.reset("arming")
                return None
            far = self._return_point(sw)
            if far is not None:
                self.points = self.points[: far + 1]
                return self._finish(t)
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

    def _return_point(self, scale):
        """Index of the far end if the stroke is a straight line turning back on itself."""
        pts = self.points
        if len(pts) < 4:
            return None
        start = pts[0]
        far = max(range(len(pts)), key=lambda i: math.dist(start, pts[i]))
        reach = math.dist(start, pts[far])
        if reach / scale < self.cfg.min_path or far == len(pts) - 1:
            return None
        here = pts[-1]
        if reach - math.dist(start, here) < self.cfg.return_back * reach:
            return None
        if reach / (path_length(pts[: far + 1]) or 1) < self.cfg.return_straightness:
            return None                                   # curved on the way out: circle, check
        (x0, y0), (x1, y1) = start, pts[far]
        off_line = abs((x1 - x0) * (here[1] - y0) - (y1 - y0) * (here[0] - x0)) / reach
        if off_line > self.cfg.return_off_line * reach:
            return None                                   # turned a corner: Z
        return far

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


RECOGNIZERS = ("one_dollar", "dollarpy")
# Score needed to accept a stroke. $1 scores are 1 - distance / half-diagonal, so they sit
# higher than DollarPy's for the same quality of match.
DEFAULT_MIN_SCORE = {"one_dollar": 0.80, "dollarpy": 0.40}


class GestureClassifier:
    """Classifies a fingertip stroke as a Maestro-mode gesture.

    Phase IV: recognizer="one_dollar" (default) uses the $1 Unistroke Recognizer in
    vision/dollar/one_dollar.py, the same one that classifies tracked objects' paths.
    recognizer="dollarpy" keeps the Phase II DollarPy ($P) path.
    """

    def __init__(self, template_dir=None, min_score=None, use_builtin=True, n=32, recognizer="one_dollar"):
        if recognizer not in RECOGNIZERS:
            raise ValueError(f"unknown recognizer {recognizer!r}; use one of {RECOGNIZERS}")
        self.recognizer = recognizer
        self.min_score = DEFAULT_MIN_SCORE[recognizer] if min_score is None else min_score
        if recognizer == "one_dollar":
            self._init_one_dollar(template_dir, use_builtin)
            return
        self.templates = []
        if use_builtin:
            self.templates += builtin_templates.builtin()
        if template_dir:
            self.templates += load_recorded(template_dir)
        if not self.templates:
            raise ValueError("No gesture templates loaded")
        self._recognizer = CachedRecognizer(self.templates, n)

    def _init_one_dollar(self, template_dir, use_builtin):
        from vision.dollar.one_dollar import OneDollar
        from vision.dollar.templates import default_templates
        self._one = OneDollar(default_templates() if use_builtin else {})
        for path in sorted(Path(template_dir).glob("*.json")) if template_dir else []:
            data = json.loads(path.read_text(encoding="utf-8"))
            if data["name"] in GESTURES:
                name = "line" if data["name"].startswith("swipe") else data["name"]
                self._one.add_template(name, [tuple(p) for p in data["points"]])
        if not self._one.templates:
            raise ValueError("No gesture templates loaded")
        self.templates = self._one.templates

    def classify(self, stroke):
        points = stroke.points if isinstance(stroke, Stroke) else stroke
        if len(points) < 3 or path_length(points) == 0:
            return None
        if self.recognizer == "one_dollar":
            from vision.dollar.one_dollar import name_for
            ranked = self._one.rank(points)
            score, template = self._one.best(points)
            runner_score, runner = next(((sc, n) for sc, n in ranked if n != template), (0.0, None))
            return GestureMatch(name_for(template, points), score, runner, runner_score, score >= self.min_score)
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
