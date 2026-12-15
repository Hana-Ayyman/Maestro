import numpy as np
import pytest

from vision.face.identify import FaceBox, FaceStage, age_band_of, match

E = {u: np.eye(128)[i] for i, u in enumerate(["U1", "U2", "U3"])}


def noisy(v, rng, s=0.05):
    w = v + rng.normal(0, s, v.shape)
    return w / np.linalg.norm(w)


class Fakes:
    def __init__(self):
        self.faces = []          # list of (bbox, true identity vector or None)
        self.rng = np.random.default_rng(0)

    def detector(self, frame):
        return [FaceBox(bbox, None, ident) for bbox, ident in self.faces]

    def embedder(self, frame, face):
        return noisy(face.tag, self.rng) if face.tag is not None else noisy(np.eye(128)[100], self.rng)

    def demographics(self, frame, face):
        return "female", "adult"


def stage(f, **kw):
    return FaceStage(f.detector, f.embedder, f.demographics, {u: [v] for u, v in E.items()}, **kw)


def run(st, seconds, t0=0.0, fps=10):
    out, shared = [], {}
    for i in range(int(seconds * fps)):
        out += st.process(None, t0 + i / fps, shared)
    return out, shared


def test_cosine_match_picks_enrolled_user():
    rng = np.random.default_rng(1)
    assert match(noisy(E["U2"], rng), {u: [v] for u, v in E.items()}) == ("U2", pytest.approx(1.0, abs=0.2))


def test_below_threshold_is_unknown():
    uid, score = match(np.eye(128)[50], {u: [v] for u, v in E.items()})
    assert uid == "unknown" and score < 0.363


def test_identity_needs_1s_stability():
    f = Fakes()
    f.faces = [((100, 100, 120, 120), E["U2"])]
    st = stage(f)
    out, _ = run(st, 0.8)
    assert not [m for m in out if m[0] == "face_identified"]
    out, _ = run(st, 0.5, t0=0.8)
    ids = [m for m in out if m[0] == "face_identified"]
    assert len(ids) == 1
    assert ids[0][1]["user_id"] == "U2" and ids[0][1]["estimated"] is False


def test_unknown_face_carries_estimates():
    f = Fakes()
    f.faces = [((100, 100, 120, 120), None)]
    out, _ = run(stage(f), 1.5)
    d = [m for m in out if m[0] == "face_identified"][0][1]
    assert d["user_id"] == "unknown" and d["gender"] == "female" and d["age_band"] == "adult" and d["estimated"] is True


def test_largest_face_wins():
    f = Fakes()
    f.faces = [((10, 10, 40, 40), E["U1"]), ((200, 100, 160, 160), E["U3"])]
    out, shared = run(stage(f), 1.5)
    assert [m[1]["user_id"] for m in out if m[0] == "face_identified"] == ["U3"]
    assert shared["faces"][0].bbox == (200, 100, 160, 160)


def test_face_lost_after_3s():
    f = Fakes()
    f.faces = [((100, 100, 120, 120), E["U2"])]
    st = stage(f)
    run(st, 1.5)
    f.faces = []
    out, _ = run(st, 2.5, t0=1.5)
    assert not [m for m in out if m[0] == "face_lost"]
    out, _ = run(st, 1.0, t0=4.0)
    assert [m for m in out if m[0] == "face_lost"] == [("face_lost", {"user_id": "U2"})]


def test_identity_change_reemits():
    f = Fakes()
    f.faces = [((100, 100, 120, 120), E["U2"])]
    st = stage(f)
    run(st, 1.5)
    f.faces = [((100, 100, 120, 120), E["U1"])]
    out, _ = run(st, 1.5, t0=1.5)
    assert [m[1]["user_id"] for m in out if m[0] == "face_identified"] == ["U1"]


def enrollment(out, phase):
    return [d for t, d in out if t == "enrollment" and d["phase"] == phase]


def test_enrollment_from_the_web_app_saves_and_identifies(tmp_path):
    f = Fakes()
    f.faces = [((100, 100, 120, 120), np.eye(128)[7])]          # a face nobody enrolled
    st = stage(f, enrolled_dir=tmp_path)
    out, _ = run(st, 1.5)
    assert [m[1]["user_id"] for m in out if m[0] == "face_identified"] == ["unknown"]

    assert st.on_message({"type": "enrollment", "data": {"phase": "start", "user_id": "U5"}}) == [
        ("enrollment", {"phase": "progress", "user_id": "U5", "taken": 0, "count": 5})]
    out, _ = run(st, 6.0, t0=1.5)
    assert [d["taken"] for d in enrollment(out, "progress")] == [1, 2, 3, 4, 5]
    assert enrollment(out, "result") == [{"phase": "result", "ok": True, "user_id": "U5",
                                          "enrolled": ["U1", "U2", "U3", "U5"]}]
    assert np.load(tmp_path / "U5.npy").shape == (5, 128)
    # the same face is announced again, now as U5
    assert [m[1]["user_id"] for m in out if m[0] == "face_identified"] == ["U5"]


def test_enrollment_gives_up_without_a_face(tmp_path):
    f = Fakes()
    st = stage(f, enrolled_dir=tmp_path)
    st.on_message({"type": "enrollment", "data": {"phase": "start", "user_id": "U5"}})
    out, _ = run(st, 11.0)
    assert enrollment(out, "result") == [{"phase": "result", "ok": False, "user_id": "U5", "reason": "no_face",
                                          "enrolled": ["U1", "U2", "U3"]}]
    assert not (tmp_path / "U5.npy").exists()


def test_enrollment_cancel_status_and_remove(tmp_path):
    f = Fakes()
    f.faces = [((100, 100, 120, 120), E["U2"])]
    st = stage(f, enrolled_dir=tmp_path)
    np.save(tmp_path / "U2.npy", np.array([E["U2"]]))
    st.on_message({"type": "enrollment", "data": {"phase": "start", "user_id": "U5"}})
    st.on_message({"type": "enrollment", "data": {"phase": "cancel"}})
    out, _ = run(st, 6.0)
    assert not enrollment(out, "progress") and "U5" not in st.enrolled

    status = ("enrollment", {"phase": "status", "enrolled": ["U1", "U2", "U3"]})
    assert st.on_message({"type": "enrollment", "data": {"phase": "status"}}) == [status]
    assert st.on_message({"type": "enrollment", "data": {"phase": "remove", "user_id": "U2"}}) == [
        ("enrollment", {"phase": "status", "enrolled": ["U1", "U3"]})]
    assert not (tmp_path / "U2.npy").exists()
    out, _ = run(st, 1.5, t0=6.0)                                # U2's face is a stranger again
    assert [m[1]["user_id"] for m in out if m[0] == "face_identified"] == ["unknown"]


def test_enrollment_ignores_bad_user_ids(tmp_path):
    st = stage(Fakes(), enrolled_dir=tmp_path)
    for uid in ("../U1", "guest", "", None, 5):
        assert st.on_message({"type": "enrollment", "data": {"phase": "start", "user_id": uid}}) == []
        assert st.on_message({"type": "enrollment", "data": {"phase": "remove", "user_id": uid}}) == []
    assert st._enroll is None and sorted(st.enrolled) == ["U1", "U2", "U3"]


def test_age_bucket_mapping():
    assert age_band_of("(0-2)") == "child"
    assert age_band_of("(8-12)") == "child"
    assert age_band_of("(25-32)") == "adult"
    assert age_band_of("(48-53)") == "adult"
    assert age_band_of("(60-100)") == "senior"



MODELS = __import__("pathlib").Path(__file__).resolve().parent.parent / "models"


@pytest.mark.skipif(not (MODELS / "face_recognition_sface_2021dec.onnx").exists(), reason="run scripts/get_models.py first")
def test_real_models_load_and_run_on_an_empty_frame():
    from vision.face.identify import AgeGender, FaceBox, SFaceEmbedder, YuNetDetector
    frame = np.zeros((480, 640, 3), np.uint8)
    assert YuNetDetector(MODELS / "face_detection_yunet_2023mar.onnx")(frame) == []
    SFaceEmbedder(MODELS / "face_recognition_sface_2021dec.onnx")
    gender, band = AgeGender(MODELS)(np.full((480, 640, 3), 128, np.uint8),
                                     FaceBox((200, 150, 160, 160), crop=np.zeros((160, 160, 3), np.uint8)))
    assert gender in ("male", "female") and band in ("child", "adult", "senior")


if __name__ == "__main__":
    import sys
    import pytest
    sys.exit(pytest.main([__file__, "-q"]))
