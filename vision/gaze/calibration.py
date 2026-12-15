"""Gaze calibration: maps eye features to stage pixels (1440 x 900).

The user looks at 9 dots (10 %, 50 %, 90 % of the stage in each direction) while the camera
records eye features; a degree-2 polynomial ridge regression is fitted from features to
(x, y). This is the standard regression-based approach for webcam gaze estimation
(e.g. WebGazer, Papoutsaki et al. 2016).

Only the eye features are fitted (the first EYE_FEATURES of stage.eye_features: where each
iris sits in its eye). The head is held still during calibration, so the head features
(yaw, pitch, face position) hardly vary there and nothing can be learned about them; fitting
them anyway made a head movement of 1 % of the camera frame throw the gaze thousands of
pixels off the stage. For the same reason a feature's spread is never taken to be below
MIN_SPREAD, and the ridge penalty grows with the number of samples.
"""
import itertools
import json
from pathlib import Path

import numpy as np

STAGE_W, STAGE_H = 1440, 900
CALIBRATION_POINTS = [(int(STAGE_W * fx), int(STAGE_H * fy)) for fy in (0.1, 0.5, 0.9) for fx in (0.1, 0.5, 0.9)]
EYE_FEATURES = 4        # left h, left v, right h, right v
MIN_SPREAD = 0.02       # smallest standard deviation used to scale a feature (they are ratios, about 0-1)


def poly2(z):
    """1, z_i, z_i * z_j (i <= j)."""
    z = np.asarray(z, dtype=np.float64)
    terms = [1.0] + list(z) + [z[i] * z[j] for i, j in itertools.combinations_with_replacement(range(len(z)), 2)]
    return np.array(terms)


class GazeCalibration:
    def __init__(self, alpha=0.01):
        self.alpha = alpha               # ridge penalty per sample
        self.samples = []                # (eye features, target)
        self.mean = self.std = self.coef = None

    def add(self, feature, target):
        self.samples.append((np.asarray(feature, dtype=np.float64)[:EYE_FEATURES], tuple(target)))

    def fit(self):
        """Fit and return the mean error in pixels on the calibration samples."""
        F = np.array([f for f, _ in self.samples])
        T = np.array([t for _, t in self.samples], dtype=np.float64)
        self.mean, self.std = F.mean(axis=0), np.maximum(F.std(axis=0), MIN_SPREAD)
        X = np.array([poly2((f - self.mean) / self.std) for f in F])
        penalty = self.alpha * len(F) * np.eye(X.shape[1])
        penalty[0, 0] = 0.0                              # not the intercept
        self.coef = np.linalg.solve(X.T @ X + penalty, X.T @ T)      # (terms, 2)
        pred = X @ self.coef
        return float(np.mean(np.hypot(*(pred - T).T)))

    def predict(self, feature):
        z = (np.asarray(feature, dtype=np.float64)[:EYE_FEATURES] - self.mean) / self.std
        x, y = poly2(z) @ self.coef
        return float(x), float(y)

    def save(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(json.dumps({"alpha": self.alpha, "mean": self.mean.tolist(), "std": self.std.tolist(),
                                          "coef": self.coef.tolist()}), encoding="utf-8")

    @classmethod
    def load(cls, path):
        """The saved calibration, or None for a file from the older model (calibrate again)."""
        d = json.loads(Path(path).read_text(encoding="utf-8"))
        if len(d["mean"]) != EYE_FEATURES:
            return None
        c = cls(d["alpha"])
        c.mean, c.std, c.coef = np.array(d["mean"]), np.array(d["std"]), np.array(d["coef"])
        return c
