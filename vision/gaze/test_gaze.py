import numpy as np

from vision.gaze.calibration import CALIBRATION_POINTS, GazeCalibration
from vision.gaze.one_euro import OneEuro
from vision.gaze.stage import GazeStage


def true_map(f):
    """A made-up smooth mapping from 4 eye features to stage pixels."""
    x = 720 + 3000 * f[0] + 400 * f[2] + 900 * f[0] * f[1]
    y = 450 + 2500 * f[1] - 300 * f[3] + 600 * f[1] ** 2
    return x, y


def features_for(target, rng):
    # invert approximately by search over a grid, then add noise
    tx, ty = target
    best, bd = None, 1e18
    for a in np.linspace(-0.3, 0.3, 61):
        for b in np.linspace(-0.25, 0.25, 51):
            f = np.array([a, b, 0.1, 0.05])
            x, y = true_map(f)
            d = (x - tx) ** 2 + (y - ty) ** 2
            if d < bd:
                best, bd = f, d
    return best + rng.normal(0, 0.002, 4)


def test_nine_calibration_points_cover_the_stage():
    xs = sorted({x for x, _ in CALIBRATION_POINTS})
    ys = sorted({y for _, y in CALIBRATION_POINTS})
    assert len(CALIBRATION_POINTS) == 9 and xs == [144, 720, 1296] and ys == [90, 450, 810]


def test_fit_recovers_synthetic_mapping():
    rng = np.random.default_rng(0)
    cal = GazeCalibration()
    for p in CALIBRATION_POINTS:
        for _ in range(15):
            cal.add(features_for(p, rng), p)
    err = cal.fit()
    assert err < 40
    held_out = [(400, 300), (1000, 600), (720, 200)]
    errs = [np.hypot(*(np.array(cal.predict(features_for(p, rng))) - p)) for p in held_out]
    assert max(errs) < 60


def camera_features(target, rng, head_shift=(0, 0, 0, 0)):
    """The 8 features of stage.eye_features for someone looking at `target`: 4 eye ratios that follow
    the gaze, then yaw, pitch and face position, which barely vary while the head is held still
    (spreads as measured in a real calibration)."""
    u, v = (target[0] - 720) / 1440, (target[1] - 450) / 900
    f = np.array([0.43 + 0.12 * u, 0.39 + 0.08 * v, 0.54 + 0.12 * u, 0.385 + 0.08 * v, 0.051, 0.014, 0.5165, 0.70])
    f[4:] += head_shift
    return f + rng.normal(0, [0.004, 0.004, 0.004, 0.006, 0.005, 0.002, 0.0013, 0.002])


def test_small_head_movement_does_not_throw_the_gaze_off_screen():
    """Regression: calibrating with a still head and then moving it by 2-5 % of the camera frame sent
    every gaze point thousands of pixels off the stage (so the heatmap piled up in the corners)."""
    held_out = [(x, y) for x in (200, 720, 1250) for y in (150, 450, 750)]
    for seed in range(5):
        rng = np.random.default_rng(seed)
        cal = GazeCalibration()
        for p in CALIBRATION_POINTS:
            for _ in range(18):
                cal.add(camera_features(p, rng), p)
        assert cal.fit() < 80
        for shift in [(0, 0, 0, 0), (0, 0, 0.02, 0), (0, 0, 0.05, 0), (0, 0, 0, 0.03), (0.03, 0, 0, 0)]:
            errs = [np.hypot(*(np.array(cal.predict(camera_features(p, rng, shift))) - p)) for p in held_out]
            assert max(errs) < 250, (seed, shift, max(errs))


def test_old_calibration_files_are_not_loaded(tmp_path):
    """Files saved by the model that used the head features must be redone, not reused."""
    import json
    (tmp_path / "U1.json").write_text(json.dumps({"alpha": 0.001, "mean": [0] * 8, "std": [1] * 8, "coef": [[0, 0]] * 45}))
    assert GazeCalibration.load(tmp_path / "U1.json") is None


def test_save_and_load(tmp_path):
    rng = np.random.default_rng(1)
    cal = GazeCalibration()
    for p in CALIBRATION_POINTS:
        for _ in range(5):
            cal.add(features_for(p, rng), p)
    cal.fit()
    f = features_for((500, 500), rng)
    cal.save(tmp_path / "U2.json")
    other = GazeCalibration.load(tmp_path / "U2.json")
    assert np.allclose(other.predict(f), cal.predict(f))


def test_experiment_keeps_the_participants_calibration(tmp_path):
    rng = np.random.default_rng(1)
    cal = GazeCalibration()
    for p in CALIBRATION_POINTS:
        for _ in range(5):
            cal.add(features_for(p, rng), p)
    cal.fit()
    cal.save(tmp_path / "U1.json")
    st = GazeStage(None, user_dir=tmp_path)
    st.on_message({"type": "ui_state", "data": {"user_id": "U1"}})
    mine = st.calibration
    assert mine is not None
    st.on_message({"type": "ui_state", "data": {"user_id": "U2", "experiment": True}})    # the shared profile
    assert st.calibration is mine
    st.on_message({"type": "ui_state", "data": {"user_id": "U2", "experiment": False}})   # really someone else
    assert st.calibration is None


def test_one_euro_reduces_jitter():
    rng = np.random.default_rng(2)
    f = OneEuro(min_cutoff=1.0, beta=0.007)
    raw = [500 + rng.normal(0, 25) for _ in range(120)]
    out = [f(x, i / 30) for i, x in enumerate(raw)]
    assert np.std(out[30:]) < np.std(raw[30:]) / 2


class FakeFeatures:
    def __init__(self):
        self.value = np.array([0.0, 0.0, 0.1, 0.05])

    def __call__(self, frame, shared):
        return self.value


def run(st, seconds, t0=0.0, fps=30):
    out = []
    for i in range(int(seconds * fps)):
        out += st.process(None, t0 + i / fps, {})
    return out


def test_no_points_before_calibration():
    st = GazeStage(FakeFeatures())
    assert run(st, 1.0) == []


def test_calibration_flow_then_rate_limited_points():
    rng = np.random.default_rng(3)
    feats = FakeFeatures()
    st = GazeStage(feats, user_dir=None)
    replies = st.on_message({"type": "calibration", "data": {"phase": "start", "user_id": "U2"}})
    t = 0.0
    for p in CALIBRATION_POINTS:
        st.on_message({"type": "calibration", "data": {"phase": "point", "x": p[0], "y": p[1]}})
        for _ in range(20):
            feats.value = features_for(p, rng)
            st.process(None, t, {})
            t += 1 / 30
    replies = st.on_message({"type": "calibration", "data": {"phase": "done"}})
    assert replies and replies[0][0] == "calibration" and replies[0][1]["phase"] == "result"
    assert replies[0][1]["error_px"] < 60
    feats.value = features_for((720, 450), rng)
    out = run(st, 2.0, t0=t + 1)
    assert 25 <= len(out) <= 31                         # about 15 per second
    x, y = out[-1][1]["x"], out[-1][1]["y"]
    assert abs(x - 720) < 80 and abs(y - 450) < 80


def test_points_are_clamped_to_the_stage():
    st = GazeStage(FakeFeatures())
    st.calibration = type("C", (), {"predict": staticmethod(lambda f: (5000.0, -300.0))})()
    out = run(st, 0.5)
    assert out and out[-1][1]["x"] == 1440 and out[-1][1]["y"] == 0


if __name__ == "__main__":
    import sys
    import pytest
    sys.exit(pytest.main([__file__, "-q"]))
