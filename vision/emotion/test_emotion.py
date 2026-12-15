import numpy as np

from vision.emotion.ferplus import LABELS, EmotionStage, preprocess


class FakeClassifier:
    def __init__(self):
        self.label = "neutral"

    def __call__(self, crop):
        p = np.full(len(LABELS), 0.02)
        p[LABELS.index(self.label)] = 0.86
        return p


def run(st, seconds, t0=0.0, fps=30):
    out = []
    shared = {"faces": [type("F", (), {"crop": np.zeros((64, 64, 3), np.uint8)})()]}
    for i in range(int(seconds * fps)):
        out += st.process(None, t0 + i / fps, shared)
    return out


def test_labels_are_ferplus_order():
    assert LABELS == ["neutral", "happy", "surprise", "sad", "angry", "disgust", "fear", "contempt"]


def test_preprocess_shape_is_1x1x64x64():
    x = preprocess(np.zeros((120, 90, 3), np.uint8))
    assert x.shape == (1, 1, 64, 64) and x.dtype == np.float32


def test_emits_after_hold():
    clf = FakeClassifier()
    st = EmotionStage(clf, every=1, hold_s=2.0)
    run(st, 1.0)
    clf.label = "happy"
    out = run(st, 1.0, t0=1.0)
    assert not out                                     # not held long enough yet
    out = run(st, 3.0, t0=2.0)
    assert [m for m in out if m[1]["emotion"] == "happy"]


def test_smoothing_ignores_single_frame_spike():
    clf = FakeClassifier()
    st = EmotionStage(clf, every=1, hold_s=2.0)
    out = run(st, 3.0)
    clf.label = "angry"
    out += run(st, 1 / 30, t0=3.0)
    clf.label = "neutral"
    out += run(st, 3.0, t0=3.04)
    assert not [m for m in out if m[1]["emotion"] == "angry"]


def test_no_face_no_messages():
    st = EmotionStage(FakeClassifier(), every=1)
    assert st.process(None, 0.0, {"faces": []}) == []



MODELS = __import__("pathlib").Path(__file__).resolve().parent.parent / "models"


@__import__("pytest").mark.skipif(not (MODELS / "emotion-ferplus-8.onnx").exists(), reason="run scripts/get_models.py first")
def test_real_ferplus_returns_a_distribution():
    from vision.emotion.ferplus import FerPlus
    p = FerPlus(MODELS / "emotion-ferplus-8.onnx")(np.full((90, 80, 3), 120, np.uint8))
    assert p.shape == (8,) and abs(p.sum() - 1) < 1e-5


if __name__ == "__main__":
    import sys
    import pytest
    sys.exit(pytest.main([__file__, "-q"]))
