"""Offline tests for the segmenter and the DollarPy classifier.

Run:  python test_recognizer.py        (prints a confusion table, then runs tests)
"""
import math
import random
import unittest
from collections import Counter

import templates as T
from gesture_recognizer import GESTURES, GestureClassifier, GestureSegmenter

FPS = 30


def _wobble(points, rng, size, noise=0.03, rotate_deg=12):
    """Rotate, stretch, resize and jitter a shape the way a real arm would."""
    a = math.radians(rng.uniform(-rotate_deg, rotate_deg))
    sx, sy = rng.uniform(0.8, 1.2), rng.uniform(0.8, 1.2)
    k = size / T.SIZE
    out = []
    for x, y in points:
        x, y = x * sx * k, y * sy * k
        x, y = x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)
        out.append((x + rng.gauss(0, noise * size) + 300, y + rng.gauss(0, noise * size) + 300))
    return out


def sample_gesture(name, rng, size=None):
    size = size or rng.uniform(150, 400)
    if name.startswith("swipe"):
        pts = T.swipe(name in ("swipe_left", "swipe_right"), rng.uniform(-0.15, 0.15))
        if name in ("swipe_left", "swipe_up"):
            pts = pts[::-1]
    elif name == "circle":
        pts = T.circle(rng.uniform(0, 360), rng.uniform(0.75, 1.3))
        if rng.random() < 0.5:
            pts = pts[::-1]
    elif name == "check":
        pts = T.check(rng.uniform(0.25, 0.45), rng.uniform(0.25, 0.5))
    else:
        pts = T.z(rng.uniform(-0.1, 0.2))
    return _wobble(pts, rng, size)


def random_motion(rng, steps=40, size=250):
    """A random wander - should not be accepted as any gesture."""
    x, y, heading = 300.0, 300.0, rng.uniform(0, 2 * math.pi)
    pts = [(x, y)]
    for _ in range(steps):
        heading += rng.gauss(0, 0.9)
        x += math.cos(heading) * size / 12
        y += math.sin(heading) * size / 12
        pts.append((x, y))
    return pts


class ClassifierTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.clf = GestureClassifier()

    def test_accuracy_on_noisy_gestures(self):
        rng = random.Random(7)
        correct = total = 0
        for name in GESTURES:
            for _ in range(25):
                match = self.clf.classify(sample_gesture(name, rng))
                total += 1
                correct += match.accepted and match.name == name
        self.assertGreaterEqual(correct / total, 0.85)

    def test_swipe_direction(self):
        rng = random.Random(1)
        for name in ("swipe_left", "swipe_right", "swipe_up", "swipe_down"):
            for _ in range(10):
                self.assertEqual(self.clf.classify(sample_gesture(name, rng)).name, name)

    def test_random_motion_mostly_rejected(self):
        rng = random.Random(3)
        accepted = sum(self.clf.classify(random_motion(rng)).accepted for _ in range(100))
        self.assertLessEqual(accepted, 15)


class SegmenterTest(unittest.TestCase):
    """Simulated wrist: shoulders at y=300, 150 px wide, so the zone line is y=420."""

    SHOULDER = (320, 300)
    WIDTH = 150

    def run_frames(self, path):
        seg = GestureSegmenter()
        strokes = []
        for i, wrist in enumerate(path):
            stroke = seg.update(i / FPS, wrist, self.SHOULDER, self.WIDTH)
            if stroke:
                strokes.append(stroke)
        return strokes

    @staticmethod
    def move(a, b, seconds):
        n = max(1, int(seconds * FPS))
        return [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(1, n + 1)]

    @staticmethod
    def hold(p, seconds):
        return [p] * int(seconds * FPS)

    def test_raise_swipe_lower(self):
        rest, up, right = (320, 600), (250, 280), (520, 280)
        path = (self.hold(rest, 0.5) + self.move(rest, up, 0.4) + self.hold(up, 0.5)
                + self.move(up, right, 0.35) + self.hold(right, 0.5) + self.move(right, rest, 0.4)
                + self.hold(rest, 0.5))
        strokes = self.run_frames(path)
        self.assertEqual(len(strokes), 1)
        self.assertEqual(GestureClassifier().classify(strokes[0]).name, "swipe_right")

    def test_raising_and_lowering_alone_is_not_a_gesture(self):
        rest, up = (320, 600), (320, 250)
        path = self.hold(rest, 0.5) + self.move(rest, up, 0.4) + self.hold(up, 0.8) + self.move(up, rest, 0.4)
        self.assertEqual(self.run_frames(path), [])

    def test_two_gestures_in_a_row(self):
        a, b = (220, 280), (480, 280)
        path = (self.hold(a, 0.5) + self.move(a, b, 0.35) + self.hold(b, 0.6)
                + self.move(b, a, 0.35) + self.hold(a, 0.5))
        clf = GestureClassifier()
        names = [clf.classify(s).name for s in self.run_frames(path)]
        self.assertEqual(names, ["swipe_right", "swipe_left"])

    def test_lost_wrist_cancels(self):
        seg = GestureSegmenter()
        a, b = (220, 280), (480, 280)
        frames = self.hold(a, 0.5) + self.move(a, b, 0.2)
        for i, w in enumerate(frames):
            seg.update(i / FPS, w, self.SHOULDER, self.WIDTH)
        self.assertEqual(seg.state, "recording")
        seg.update(len(frames) / FPS, None)
        self.assertEqual(seg.state, "out")


def confusion_report(per_class=40, seed=11):
    clf = GestureClassifier()
    rng = random.Random(seed)
    print(f"min_score = {clf.min_score}")
    print(f"{'gesture':<12} {'correct':>8} {'rejected':>9}  mistaken for")
    for name in GESTURES:
        hits = rejected = 0
        wrong = Counter()
        scores = []
        for _ in range(per_class):
            m = clf.classify(sample_gesture(name, rng))
            scores.append(m.score)
            if not m.accepted:
                rejected += 1
            elif m.name == name:
                hits += 1
            else:
                wrong[m.name] += 1
        print(f"{name:<12} {hits:>5}/{per_class} {rejected:>9}  {dict(wrong) or '-'}"
              f"   (score min {min(scores):.2f}, mean {sum(scores) / len(scores):.2f})")
    noise = [clf.classify(random_motion(rng)) for _ in range(per_class * 2)]
    acc = [m for m in noise if m.accepted]
    print(f"{'random':<12} accepted {len(acc)}/{len(noise)}  {dict(Counter(m.name for m in acc))}"
          f"   (score mean {sum(m.score for m in noise) / len(noise):.2f})")


if __name__ == "__main__":
    confusion_report()
    unittest.main(verbosity=1)
