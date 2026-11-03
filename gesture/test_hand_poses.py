"""Offline tests for hand poses (finger states) and the hold-to-fire detector.

Run:  python test_hand_poses.py        (prints a confusion table, then runs tests)
"""
import math
import random
import unittest
from collections import Counter

import hand_poses as H

# Hand-drawn landmark sets: right hand, palm to the camera, image coords
# (y down), wrist at the origin, palm about 100 px long.
OPEN = [(0, 0), (-30, -20), (-55, -45), (-72, -70), (-85, -92),
        (-25, -95), (-30, -135), (-33, -160), (-35, -182),
        (0, -100), (0, -145), (0, -172), (0, -195),
        (22, -95), (26, -135), (28, -160), (30, -180),
        (42, -82), (52, -112), (58, -132), (62, -150)]
FIST = [(0, 0), (-30, -20), (-45, -45), (-30, -62), (-10, -70),
        (-25, -95), (-27, -115), (-25, -90), (-22, -75),
        (0, -100), (0, -120), (0, -95), (0, -78),
        (22, -95), (24, -113), (22, -90), (20, -75),
        (42, -82), (45, -98), (42, -80), (38, -68)]
# Fist seen side-on (knuckles stacked vertically) with the thumb up.
THUMB_UP = [(0, 0), (25, -30), (40, -55), (45, -85), (48, -110),
            (55, -40), (80, -38), (75, -25), (62, -25),
            (60, -20), (85, -18), (78, -5), (64, -5),
            (58, 0), (82, 2), (75, 12), (62, 12),
            (52, 18), (74, 20), (68, 28), (58, 28)]
CHAINS = [range(1, 5), range(5, 9), range(9, 13), range(13, 17), range(17, 21)]


def mix(base, other, fingers):
    """base hand with the listed fingers (0 = thumb .. 4 = pinky) taken from other."""
    out = list(base)
    for f in fingers:
        for i in CHAINS[f]:
            out[i] = other[i]
    return out


def rotate(points, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return [(x * c - y * s, x * s + y * c) for x, y in points]


POINT_UP = mix(FIST, OPEN, [1])
LOVE_YOU = mix(FIST, OPEN, [0, 1, 4])
# pose -> (base hand, rotation of the base, how far it may tilt either way)
CASES = {
    "open_palm": (OPEN, 0, 40),
    "fist": (FIST, 0, 40),
    "love_you": (LOVE_YOU, 0, 40),
    "thumb_up": (THUMB_UP, 0, 30),
    "thumb_right": (THUMB_UP, 90, 30),
    "thumb_down": (THUMB_UP, 180, 30),
    "thumb_left": (THUMB_UP, 270, 30),
    "point_up": (POINT_UP, 0, 30),
    "point_down": (POINT_UP, 180, 30),
}
MIRRORED = {"thumb_left": "thumb_right", "thumb_right": "thumb_left"}


def sample_hand(name, rng, noise=0.03):
    """A pose as a camera might see it: tilted, either hand, any size, jittered, with depth noise."""
    base, turn, tilt = CASES[name]
    hand = rotate(base, turn + rng.uniform(-tilt, tilt))
    if rng.random() < 0.5:                       # left hand: mirror image
        hand, name = [(-x, y) for x, y in hand], MIRRORED.get(name, name)
    k = rng.uniform(0.4, 1.6)
    j = noise * 100 * k
    return name, [(x * k + rng.gauss(0, j) + 320, y * k + rng.gauss(0, j) + 240, rng.gauss(0, j))
                  for x, y in hand]


class ClassifierTest(unittest.TestCase):
    def test_every_pose(self):
        rng = random.Random(4)
        for name in CASES:
            hits = 0
            for _ in range(30):
                expected, hand = sample_hand(name, rng)
                hits += H.classify_hand(hand) == expected
            self.assertGreaterEqual(hits, 28, name)

    def test_half_open_hand_is_not_a_pose(self):
        # Index and middle up (a "victory" sign) is not in the vocabulary.
        self.assertIsNone(H.classify_hand(mix(FIST, OPEN, [1, 2])))


class DetectorTest(unittest.TestCase):
    FPS = 30

    def run_frames(self, names, moving=False):
        det = H.StaticPoseDetector()
        fired = []
        for i, name in enumerate(names):
            wrist = (300 + (i * 10 if moving else 0), 300)
            out = det.update(i / self.FPS, name, wrist, 100)
            if out:
                fired.append((round(i / self.FPS, 2), out))
        return fired

    def frames(self, name, seconds):
        return [name] * int(seconds * self.FPS)

    def test_fires_once_after_hold(self):
        fired = self.run_frames(self.frames("open_palm", 3))
        self.assertEqual([n for _, n in fired], ["open_palm"])
        self.assertAlmostEqual(fired[0][0], 0.5, delta=0.05)

    def test_short_flash_does_not_fire(self):
        self.assertEqual(self.run_frames(self.frames(None, 0.3) + self.frames("fist", 0.3) + self.frames(None, 1)), [])

    def test_glitchy_reading_still_fires(self):
        # thumbs up read correctly only 2 frames out of 3: the hold must still complete.
        names = ["thumb_up", "thumb_up", None] * 20
        self.assertEqual([n for _, n in self.run_frames(names)], ["thumb_up"])

    def test_misread_frames_do_not_restart_hold(self):
        names = self.frames("point_down", 0.3) + ["fist"] * 3 + self.frames("point_down", 0.3)
        fired = self.run_frames(names)
        self.assertEqual([n for _, n in fired], ["point_down"])
        self.assertLess(fired[0][0], 0.6)

    def test_flicker_does_not_refire(self):
        names = self.frames("open_palm", 1) + [None] * 3 + self.frames("open_palm", 2)
        self.assertEqual([n for _, n in self.run_frames(names)], ["open_palm"])

    def test_release_and_show_again_refires(self):
        names = self.frames("open_palm", 1) + self.frames(None, 0.5) + self.frames("open_palm", 1)
        self.assertEqual([n for _, n in self.run_frames(names)], ["open_palm", "open_palm"])

    def test_switching_pose_fires_the_new_one(self):
        names = self.frames("thumb_up", 1) + self.frames("thumb_down", 1)
        self.assertEqual([n for _, n in self.run_frames(names)], ["thumb_up", "thumb_down"])

    def test_fist_needs_longer_hold(self):
        """A hand closing on its way between poses passes through a fist: that must not mean Back."""
        self.assertEqual(self.run_frames(self.frames("fist", 0.8)), [])
        fired = self.run_frames(self.frames("fist", 2))
        self.assertEqual([n for _, n in fired], ["fist"])
        self.assertAlmostEqual(fired[0][0], 1.0, delta=0.05)

    def test_direction_poses_repeat_while_held(self):
        """Holding thumb-left keeps moving left, like holding an arrow key."""
        fired = self.run_frames(self.frames("thumb_left", 3))
        self.assertEqual([n for _, n in fired], ["thumb_left"] * 4)      # 0.5 s, then every 0.8 s
        self.assertAlmostEqual(fired[1][0] - fired[0][0], 0.8, delta=0.05)

    def test_other_poses_do_not_repeat(self):
        for name in ("thumb_up", "thumb_down", "open_palm", "fist"):
            self.assertEqual([n for _, n in self.run_frames(self.frames(name, 3))], [name], name)

    def test_moving_hand_pauses_repeat(self):
        det = H.StaticPoseDetector()
        fired = [det.update(i / self.FPS, "point_down", (300, 300), 100) for i in range(int(0.6 * self.FPS))]
        self.assertEqual([f for f in fired if f], ["point_down"])
        start = len(fired)
        moving = [det.update((start + i) / self.FPS, "point_down", (300 + i * 10, 300), 100) for i in range(45)]
        self.assertEqual([f for f in moving if f], [])

    def test_mode_switch_needs_longer_hold(self):
        self.assertEqual(self.run_frames(self.frames("love_you", 1.2)), [])
        self.assertEqual([n for _, n in self.run_frames(self.frames("love_you", 2))], ["love_you"])

    def test_moving_hand_does_not_fire(self):
        self.assertEqual(self.run_frames(self.frames("fist", 2), moving=True), [])


def confusion_report(per_class=100, seed=9):
    rng = random.Random(seed)
    print(f"{'pose':<12} {'correct':>9}  read as")
    for name in CASES:
        got = Counter()
        hits = 0
        for _ in range(per_class):
            expected, hand = sample_hand(name, rng)
            result = H.classify_hand(hand)
            hits += result == expected
            if result != expected:
                got[result or "nothing"] += 1
        print(f"{name:<12} {hits:>5}/{per_class}  {dict(got) or '-'}")


if __name__ == "__main__":
    confusion_report()
    unittest.main(verbosity=1)
