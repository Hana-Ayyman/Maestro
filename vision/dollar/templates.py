"""Built-in $1 templates, drawn from simple geometry (image coordinates: y grows downwards).

Names: circle (both directions), check, z, line (any swipe; the
direction is read from the stroke). Samples recorded with gesture/record_templates.py
are added on top by GestureClassifier(recognizer="one_dollar").
"""
import math


def polyline(corners, per_segment=16):
    pts = []
    for (x0, y0), (x1, y1) in zip(corners, corners[1:]):
        for i in range(per_segment):
            t = i / per_segment
            pts.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
    pts.append(corners[-1])
    return pts


def circle(clockwise=True, steps=48, r=100.0):
    sign = 1 if clockwise else -1          # clockwise on screen, where y points down
    return [(r * math.cos(sign * 2 * math.pi * i / steps), r * math.sin(sign * 2 * math.pi * i / steps))
            for i in range(steps + 1)]


def bowed_line(bend, steps=32, length=200.0):
    """A swipe pivoting at the elbow is slightly bowed."""
    return [(length * i / steps, bend * length * math.sin(math.pi * i / steps)) for i in range(steps + 1)]


def default_templates():
    return {
        "circle": [circle(True), circle(False)],
        # A tick: short stroke down, long stroke up (gestures.md).
        "check": [polyline([(0, 40), (30, 80), (100, 0)]), polyline([(0, 50), (35, 90), (100, 0)])],
        "z": [polyline([(0, 0), (100, 0), (0, 100), (100, 100)])],
        "line": [polyline([(0, 0), (200, 0)], 32), bowed_line(0.12), bowed_line(-0.12)],
    }
