import urllib.request

import numpy as np

from vision.ar.vinyl import ArStage, VinylMesh, project_disc, render


def test_projection_scales_with_anchor_width():
    small = project_disc((320, 240), 60, 0.0, (480, 640))
    big = project_disc((320, 240), 120, 0.0, (480, 640))
    w_small = small[:, 0].max() - small[:, 0].min()
    w_big = big[:, 0].max() - big[:, 0].min()
    assert 1.8 < w_big / w_small < 2.2


def test_projection_is_centered_on_anchor():
    pts = project_disc((300, 200), 100, 0.0, (480, 640))
    cx = (pts[:, 0].max() + pts[:, 0].min()) / 2
    assert abs(cx - 300) < 10
    assert pts[:, 1].max() <= 200 + 5            # the record floats above the anchor point


def test_render_draws_near_the_anchor():
    img = np.zeros((480, 640, 3), np.uint8)
    render(img, (320, 300), 100, 30.0, "Glasshouse", "Kito & Rae")
    ys, xs = np.nonzero(img.sum(axis=2))
    assert len(xs) > 1000
    assert abs(xs.mean() - 320) < 40 and ys.max() <= 310


def test_mesh_has_rim_grooves_and_label():
    mesh = VinylMesh(segments=48)
    assert mesh.rim.shape == (48, 3) and len(mesh.grooves) >= 3 and mesh.label.shape == (48, 3)


def test_spins_only_while_playing():
    st = ArStage()
    st.track = {"title": "A", "artist": "B", "playing": True}
    st.update_angle(0.0)
    a0 = st.angle
    st.update_angle(0.5)
    assert st.angle != a0
    st.track["playing"] = False
    a1 = st.angle
    st.update_angle(1.0)
    assert st.angle == a1


def test_anchor_prefers_objects_then_hand():
    st = ArStage()
    Obj = type("O", (), {})
    o = Obj(); o.label, o.bbox, o.track_id = "cup", (100, 200, 60, 80), 4
    assert st.anchor({"objects": [o], "hand_px": None}) == ((130, 200), 60)
    hand = [(200 + i, 300 + i) for i in range(21)]
    assert st.anchor({"objects": [], "hand_px": hand})[0] == (int(hand[9][0]), int(hand[0][1] - 0))
    assert st.anchor({"objects": [], "hand_px": None}) is None


def test_ui_state_sets_track():
    st = ArStage()
    st.on_message({"type": "ui_state", "data": {"screen": "now_playing", "track": {"title": "T", "artist": "A", "playing": True}}})
    assert st.track["title"] == "T"



def test_draws_a_still_record_when_nothing_is_playing():
    st = ArStage()
    Obj = type("O", (), {})
    o = Obj(); o.label, o.bbox, o.track_id = "cup", (280, 300, 80, 100), 4
    st.process(None, 0.0, {"objects": [o], "hand_px": None})
    img = np.zeros((480, 640, 3), np.uint8)
    st.draw(img, {}, mirror=False)
    assert img.sum() > 0


if __name__ == "__main__":
    import sys
    import pytest
    sys.exit(pytest.main([__file__, "-q"]))
