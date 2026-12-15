import math
import random

from vision.dollar.one_dollar import OneDollar, classify_stroke, resample
from vision.dollar.templates import default_templates


def circle(start_deg=0.0, ccw=False, n=48, r=100.0, cx=0.0, cy=0.0):
    pts = []
    for i in range(n + 1):
        a = math.radians(start_deg) + (2 * math.pi * i / n) * (1 if ccw else -1)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def polyline(corners, per_seg=20):
    pts = []
    for (x0, y0), (x1, y1) in zip(corners, corners[1:]):
        for i in range(per_seg):
            t = i / per_seg
            pts.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
    pts.append(corners[-1])
    return pts


def check(scale=1.0):  # y grows downwards (image coordinates)
    return [(x * scale, y * scale) for x, y in polyline([(0, 40), (30, 80), (100, 0)])]


def zee(scale=1.0):
    return [(x * scale, y * scale) for x, y in polyline([(0, 0), (100, 0), (0, 100), (100, 100)])]


def jitter(pts, sigma, rng):
    return [(x + rng.gauss(0, sigma), y + rng.gauss(0, sigma)) for x, y in pts]


def test_resample_returns_n_points():
    assert len(resample(circle(), 64)) == 64
    assert len(resample([(0, 0), (1, 0), (5, 0)], 64)) == 64


def test_recognizes_circle_any_start_angle():
    rec = OneDollar(default_templates())
    for start in (0, 90, 200):
        for ccw in (False, True):
            name, score = rec.recognize(circle(start, ccw))
            assert name == "circle", (start, ccw, name)
            assert score > 0.8


def test_recognizes_check_and_z_scaled_and_jittered():
    rec = OneDollar(default_templates())
    rng = random.Random(1)
    for scale in (0.3, 3.0):
        size = 100 * scale
        assert rec.recognize(jitter(check(scale), 0.02 * size, rng))[0] == "check"
        assert rec.recognize(jitter(zee(scale), 0.02 * size, rng))[0] == "z"


def test_swipe_direction():
    assert classify_stroke(polyline([(0, 0), (200, 5)]))[0] == "swipe_right"
    assert classify_stroke(polyline([(200, 0), (0, 8)]))[0] == "swipe_left"
    assert classify_stroke(polyline([(0, 200), (6, 0)]))[0] == "swipe_up"
    assert classify_stroke(polyline([(0, 0), (-4, 200)]))[0] == "swipe_down"


def test_scribble_rejected():
    rng = random.Random(7)
    x = y = 0.0
    pts = []
    for _ in range(80):
        x += rng.uniform(-30, 30)
        y += rng.uniform(-30, 30)
        pts.append((x, y))
    assert classify_stroke(pts) is None


def test_too_short_stroke_rejected():
    assert classify_stroke([(0, 0), (1, 1)]) is None


def test_accuracy_on_noisy_samples():
    rng = random.Random(42)
    makers = {
        "circle": lambda: circle(rng.uniform(0, 360), rng.random() < .5, r=rng.uniform(40, 200)),
        "check": lambda: check(rng.uniform(.5, 2.5)),
        "z": lambda: zee(rng.uniform(.5, 2.5)),
        "swipe_right": lambda: polyline([(0, 0), (rng.uniform(150, 300), rng.uniform(-20, 20))]),
        "swipe_left": lambda: polyline([(0, 0), (-rng.uniform(150, 300), rng.uniform(-20, 20))]),
        "swipe_up": lambda: polyline([(0, 0), (rng.uniform(-20, 20), -rng.uniform(150, 300))]),
        "swipe_down": lambda: polyline([(0, 0), (rng.uniform(-20, 20), rng.uniform(150, 300))]),
    }
    total = correct = 0
    for name, make in makers.items():
        for _ in range(40):
            pts = make()
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            size = max(max(xs) - min(xs), max(ys) - min(ys))
            got = classify_stroke(jitter(pts, 0.02 * size, rng))
            total += 1
            correct += bool(got and got[0] == name)
    assert total == 280
    assert correct / total >= 0.97, correct


if __name__ == "__main__":
    import sys
    import pytest
    sys.exit(pytest.main([__file__, "-q"]))
