"""Turns a tracked object's centre path into strokes for the $1 recognizer.

A stroke starts when the object starts moving (more than `jitter_px` between frames) and
ends when it has been still for `still_s`. Strokes that are too short or too small are
dropped, so carrying a cup across the counter slowly, or a shaky hand, is not a gesture.
"""
import math

from vision.dollar.one_dollar import path_length


class TrajectoryRecorder:
    def __init__(self, still_s=0.4, jitter_px=3.0, min_points=15, min_length_px=120.0, max_s=4.0):
        self.still_s, self.jitter_px = still_s, jitter_px
        self.min_points, self.min_length_px, self.max_s = min_points, min_length_px, max_s
        self._tracks = {}          # track_id -> {"last": point, "points": [...], "moved_at": t, "start": t}

    def push(self, track_id, center, t):
        """Add the object's centre at time t. Returns a finished stroke (list of points) or None."""
        p = (float(center[0]), float(center[1]))
        s = self._tracks.get(track_id)
        if s is None:
            self._tracks[track_id] = {"last": p, "points": [], "moved_at": None, "start": None}
            return None
        moved = math.dist(s["last"], p) > self.jitter_px
        if moved:
            if not s["points"]:
                s["points"], s["start"] = [s["last"]], t
            s["moved_at"] = t
        if s["points"]:
            s["points"].append(p)
        s["last"] = p
        if s["points"] and (t - s["moved_at"] >= self.still_s or t - s["start"] > self.max_s):
            stroke, s["points"], s["moved_at"], s["start"] = s["points"], [], None, None
            while len(stroke) > 2 and math.dist(stroke[-1], stroke[-2]) <= self.jitter_px:
                stroke.pop()                       # trim the still tail
            if len(stroke) >= self.min_points and path_length(stroke) >= self.min_length_px:
                return stroke
        return None

    def forget(self, track_id):
        self._tracks.pop(track_id, None)
