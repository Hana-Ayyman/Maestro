"""The $1 Unistroke Recognizer (Wobbrock, Wilson & Li, UIST 2007), written for Maestro.

Phase IV rubric item: *Action Recognition using $1 for both Objects and Skeleton*.
One recognizer classifies two kinds of path:
  * the **skeleton**: the index fingertip path from MediaPipe Hands in Maestro mode
    (gesture/gesture_recognizer.py, recognizer="one_dollar");
  * **objects**: the centre path of an object tracked by YOLO + ByteTrack
    (vision/objects/trajectories.py).

The four steps of $1, as in the paper:
  1. resample the stroke to N equally spaced points;
  2. rotate it so its indicative angle (centroid -> first point) is 0;
  3. scale it to a reference square and translate its centroid to the origin;
  4. compare with every template at the best angle in +-45 deg (golden-section
     search, 2 deg threshold); score = 1 - d / (half the square's diagonal).

One addition from the $1 paper's own "limitations" section: a 1D stroke (a straight
swipe) is scaled uniformly instead of to a square, otherwise its noise is blown up
to full size. Because $1 is rotation invariant, all four swipes match the one "line"
template; the direction is then read from the stroke itself.
"""
import math

PHI = 0.5 * (-1.0 + math.sqrt(5.0))      # golden ratio
ANGLE_RANGE = math.radians(45.0)
ANGLE_PRECISION = math.radians(2.0)
ONE_D_RATIO = 0.30                       # min(w, h) / max(w, h) below this = a 1D stroke
STRAIGHT = 0.85                          # end-to-end distance / path length at or above this = a line
THIN = 0.20                              # spread across / spread along at or below this = a line (jittery swipe)


def path_length(points):
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))


def resample(points, n=64):
    """Step 1: N points equally spaced along the path."""
    pts = [tuple(map(float, p)) for p in points]
    if len(pts) == 1:
        return pts * n
    interval = path_length(pts) / (n - 1)
    if interval == 0:
        return [pts[0]] * n
    out = [pts[0]]
    acc = 0.0
    i = 1
    while i < len(pts):
        d = math.dist(pts[i - 1], pts[i])
        if acc + d >= interval and d > 0:
            t = (interval - acc) / d
            q = (pts[i - 1][0] + t * (pts[i][0] - pts[i - 1][0]),
                 pts[i - 1][1] + t * (pts[i][1] - pts[i - 1][1]))
            out.append(q)
            pts.insert(i, q)            # q becomes the start of the next segment
            acc = 0.0
        else:
            acc += d
        i += 1
    while len(out) < n:                 # rounding can leave the last point out
        out.append(pts[-1])
    return out[:n]


def centroid(points):
    return (sum(p[0] for p in points) / len(points), sum(p[1] for p in points) / len(points))


def indicative_angle(points):
    c = centroid(points)
    return math.atan2(c[1] - points[0][1], c[0] - points[0][0])


def rotate_by(points, angle):
    c = centroid(points)
    cos, sin = math.cos(angle), math.sin(angle)
    return [((x - c[0]) * cos - (y - c[1]) * sin + c[0], (x - c[0]) * sin + (y - c[1]) * cos + c[1])
            for x, y in points]


def scale_to(points, size):
    """Step 3a: to a size x size square, or uniformly for a 1D stroke."""
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    w, h = max(xs) - min(xs), max(ys) - min(ys)
    if max(w, h) == 0:
        return list(points)
    if min(w, h) / max(w, h) < ONE_D_RATIO:
        k = size / max(w, h)
        return [(x * k, y * k) for x, y in points]
    return [(x * size / w, y * size / h) for x, y in points]


def translate_to_origin(points):
    c = centroid(points)
    return [(x - c[0], y - c[1]) for x, y in points]


def normalize(points, n, size):
    pts = resample(points, n)
    pts = rotate_by(pts, -indicative_angle(pts))
    return translate_to_origin(scale_to(pts, size))


def path_distance(a, b):
    return sum(math.dist(p, q) for p, q in zip(a, b)) / len(a)


def distance_at_angle(points, template, angle):
    return path_distance(rotate_by(points, angle), template)


def distance_at_best_angle(points, template, a=-ANGLE_RANGE, b=ANGLE_RANGE, threshold=ANGLE_PRECISION):
    """Step 4: golden-section search for the rotation that fits the template best."""
    x1 = PHI * a + (1 - PHI) * b
    f1 = distance_at_angle(points, template, x1)
    x2 = (1 - PHI) * a + PHI * b
    f2 = distance_at_angle(points, template, x2)
    while abs(b - a) > threshold:
        if f1 < f2:
            b, x2, f2 = x2, x1, f1
            x1 = PHI * a + (1 - PHI) * b
            f1 = distance_at_angle(points, template, x1)
        else:
            a, x1, f1 = x1, x2, f2
            x2 = (1 - PHI) * a + PHI * b
            f2 = distance_at_angle(points, template, x2)
    return min(f1, f2)


class OneDollar:
    """$1 recognizer over named templates (several samples per name are fine)."""

    def __init__(self, templates=None, n=64, size=250.0):
        self.n, self.size = n, size
        self.half_diagonal = 0.5 * math.sqrt(2 * size * size)
        self.templates = []             # [(name, normalized points)]
        for name, samples in (templates or {}).items():
            for pts in samples:
                self.add_template(name, pts)

    def add_template(self, name, points):
        self.templates.append((name, normalize(points, self.n, self.size)))

    def rank(self, points):
        """[(score, name)] best first, one entry per template name."""
        candidate = normalize(points, self.n, self.size)
        best = {}
        for name, template in self.templates:
            d = distance_at_best_angle(candidate, template)
            best[name] = min(d, best.get(name, float("inf")))
        return sorted(((max(0.0, 1.0 - d / self.half_diagonal), name) for name, d in best.items()), reverse=True)

    def best(self, points):
        """(score, template name) of the best match, with the 1D rule: a nearly straight
        stroke is a line (a bowed swipe must not read as a check)."""
        ranked = self.rank(points)
        if is_straight(points):
            for score, name in ranked:
                if name == "line":
                    return score, name
        return ranked[0]

    def recognize(self, points):
        """(name, score) of the best template; score 1 = perfect."""
        if not self.templates:
            raise ValueError("no templates")
        score, name = self.best(points)
        return name, score


def thinness(points):
    """sqrt(minor / major eigenvalue) of the points' covariance: 0 = a perfect line."""
    cx, cy = centroid(points)
    sxx = sum((x - cx) ** 2 for x, _ in points)
    syy = sum((y - cy) ** 2 for _, y in points)
    sxy = sum((x - cx) * (y - cy) for x, y in points)
    half_trace, det = (sxx + syy) / 2, sxx * syy - sxy * sxy
    root = math.sqrt(max(half_trace * half_trace - det, 0.0))
    major, minor = half_trace + root, max(half_trace - root, 0.0)
    return math.sqrt(minor / major) if major > 0 else 0.0


def is_straight(points, ratio=STRAIGHT, thin=THIN):
    """A swipe: nearly straight end to end, or a thin cloud of points (hand jitter makes a
    straight swipe's path longer, but not wider)."""
    length = path_length(points)
    if length == 0:
        return False
    return math.dist(points[0], points[-1]) / length >= ratio or thinness(points) <= thin


def swipe_direction(points):
    """Which swipe a straight stroke is, from its own movement (image y grows downwards)."""
    dx = points[-1][0] - points[0][0]
    dy = points[-1][1] - points[0][1]
    if abs(dx) >= abs(dy):
        return "swipe_right" if dx > 0 else "swipe_left"
    return "swipe_down" if dy > 0 else "swipe_up"


def name_for(template_name, points):
    """Template names -> Maestro gesture names (agreement #1)."""
    if template_name == "line":
        return swipe_direction(points)
    return template_name


_default = None


def classify_stroke(points, min_score=0.80, recognizer=None):
    """Classify a skeleton or object path. Returns (gesture name, score) or None.

    None for strokes that are too short to be a gesture or score below min_score.
    """
    global _default
    if len(points) < 5 or path_length(points) < 1e-6:
        return None
    if recognizer is None:
        if _default is None:
            from .templates import default_templates
            _default = OneDollar(default_templates())
        recognizer = _default
    name, score = recognizer.recognize(points)
    if score < min_score:
        return None
    return name_for(name, points), score
