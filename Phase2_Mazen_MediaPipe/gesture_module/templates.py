"""Built-in DollarPy templates, drawn from simple geometry.

They let the module work before anyone has recorded templates. Recording a
few real samples per gesture with record_templates.py improves accuracy for
a given user and camera; recorded templates are used alongside these.

Coordinates are image-style: x to the right, y downwards, in pixels.
"""
import math

from dollarpy import Point, Template

SIZE = 200


def _polyline(corners, steps=16):
    points = []
    for (x0, y0), (x1, y1) in zip(corners, corners[1:]):
        for i in range(steps):
            f = i / steps
            points.append((x0 + (x1 - x0) * f, y0 + (y1 - y0) * f))
    points.append(corners[-1])
    return points


def swipe(horizontal, bend=0.0, steps=32):
    """A straight or slightly bowed line (arm swipes pivot at the elbow)."""
    points = []
    for i in range(steps + 1):
        f = i / steps
        along = f * SIZE
        across = bend * SIZE * math.sin(math.pi * f)
        points.append((along, across) if horizontal else (across, along))
    return points


def circle(start_deg=0.0, aspect=1.0, steps=40):
    r = SIZE / 2
    points = []
    for i in range(steps + 1):
        a = math.radians(start_deg) + 2 * math.pi * i / steps
        points.append((r * math.cos(a) * aspect, r * math.sin(a)))
    return points


def check(short=0.35, drop=0.35):
    # Short stroke down-right, then a long stroke up-right.
    return _polyline([(0, SIZE * (1 - drop)), (SIZE * short, SIZE), (SIZE, 0)])


def z(slant=0.0):
    return _polyline([(0, 0), (SIZE, 0), (slant * SIZE, SIZE), (SIZE + slant * SIZE, SIZE)])


def _template(name, points):
    min_x = min(p[0] for p in points)
    min_y = min(p[1] for p in points)
    return Template(name, [Point(x - min_x + 1, y - min_y + 1, 1) for x, y in points])


def builtin():
    shapes = []
    for bend in (-0.12, 0.0, 0.12):
        shapes.append(("swipe_right", swipe(True, bend)))
        shapes.append(("swipe_down", swipe(False, bend)))
    for start, aspect in ((0, 1.0), (90, 0.75), (180, 1.3)):
        shapes.append(("circle", circle(start, aspect)))
    for short in (0.25, 0.35, 0.45):
        for drop in (0.25, 0.5):
            shapes.append(("check", check(short, drop)))
    for slant in (-0.1, 0.05, 0.2):
        shapes.append(("z", z(slant)))
    # swipe_right / swipe_down stand for "any horizontal / vertical line";
    # gesture_recognizer picks the actual direction from the motion.
    return [_template(name, points) for name, points in shapes]
