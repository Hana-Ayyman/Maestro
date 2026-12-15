from context_module import ContextEngine

from phase4_fakes import FakeBackend, FakeClock


def m(type_, data, source="gesture"):
    return {"type": type_, "source": source, "ts": 0.0, "data": data}


def lc(out):
    return [o for o in out if o["type"] == "load_content"]


def engine(hour=20, backend=None):
    clock = FakeClock(hour)
    return ContextEngine(clock, backend or FakeBackend()), clock


def signed_in(e, uid="U2"):
    e.handle(m("user_discovered", {"user_id": uid, "device_address": "x", "rssi": -60}, "bluetooth"))
    e.handle(m("ui_state", {"screen": "home", "user_id": uid, "playing": False, "undo_open": False}, "ui"))


def test_every_load_content_carries_theme():
    e, _ = engine()
    out = lc(e.handle(m("user_discovered", {"user_id": "U2", "device_address": "x", "rssi": -60}, "bluetooth")))
    assert out and all(set(o["data"]["content"]["theme"]) == {"base", "accent", "tint", "scale"} for o in out)


def test_r2_sign_in_strongest_phone():
    e, _ = engine(hour=20)
    out = lc(e.handle(m("user_discovered", {"user_id": "U2", "device_address": "x", "rssi": -60}, "bluetooth")))
    d = out[-1]["data"]
    assert d["screen"] == "home" and d["user_id"] == "U2"
    assert d["content"]["greeting"] == "Good evening" and d["content"]["suggested"] == "Chill"
    assert d["trigger"] == {"kind": "user", "value": "U2"}


def test_r3_newcomer_prompt_then_switch_on_thumb_up():
    e, _ = engine()
    signed_in(e)
    out = lc(e.handle(m("user_discovered", {"user_id": "U3", "device_address": "y", "rssi": -50}, "bluetooth")))
    assert out[-1]["data"]["content"]["newcomer"] == "U3"
    assert out[-1]["data"]["user_id"] == "U2"
    out = lc(e.handle(m("gesture_detected", {"gesture": "thumb_up", "mode": "hand"}, "gesture")))
    assert out[-1]["data"]["user_id"] == "U3" and out[-1]["data"]["screen"] == "home"


def test_r3_newcomer_expires_after_5s():
    e, clock = engine()
    signed_in(e)
    e.handle(m("user_discovered", {"user_id": "U3", "device_address": "y", "rssi": -50}, "bluetooth"))
    clock.advance(5.1)
    out = lc(e.tick())
    assert out[-1]["data"]["content"]["newcomer"] is None


def test_r5_active_user_leaves_switches_to_other():
    e, _ = engine()
    signed_in(e)
    e.handle(m("user_discovered", {"user_id": "U3", "device_address": "y", "rssi": -50}, "bluetooth"))
    out = lc(e.handle(m("user_lost", {"user_id": "U2"}, "bluetooth")))
    assert out[-1]["data"]["user_id"] == "U3"


def test_r7_dim_then_pause_then_resume():
    e, clock = engine()
    signed_in(e)
    e.handle(m("presence_changed", {"present": False}, "gesture"))
    clock.advance(10.1)
    assert lc(e.tick())[-1]["data"]["content"]["overlay"] == "away"
    clock.advance(50)
    assert lc(e.tick())[-1]["data"]["action"] == "pause"
    assert lc(e.handle(m("presence_changed", {"present": True}, "gesture")))[-1]["data"]["content"]["overlay"] is None
    assert lc(e.handle(m("gesture_detected", {"gesture": "open_palm", "mode": "hand"}, "gesture")))[-1]["data"]["action"] == "resume"


def test_gesture_maps_by_screen():
    e, _ = engine()
    signed_in(e)
    assert lc(e.handle(m("gesture_detected", {"gesture": "point_down", "mode": "hand"}, "gesture")))[-1]["data"]["action"] == "focus_down"
    e.handle(m("ui_state", {"screen": "now_playing", "user_id": "U2", "playing": True, "undo_open": False}, "ui"))
    assert lc(e.handle(m("gesture_detected", {"gesture": "point_down", "mode": "hand"}, "gesture")))[-1]["data"]["action"] == "volume_down"


def test_r10_face_signs_in():
    e, _ = engine()
    out = lc(e.handle(m("face_identified", {"user_id": "U2", "score": 0.6, "gender": "female", "age_band": "adult", "estimated": False})))
    d = out[-1]["data"]
    assert d["user_id"] == "U2" and d["screen"] == "home"
    assert d["trigger"]["kind"] == "face"
    assert d["content"]["theme"]["accent"] == "female"


def test_r11_unknown_face_guest_theme_from_gender():
    e, _ = engine()
    out = lc(e.handle(m("face_identified", {"user_id": "unknown", "score": 0.1, "gender": "male", "age_band": "adult", "estimated": True})))
    d = out[-1]["data"]
    assert d["user_id"] == "guest"
    assert d["content"]["theme"]["accent"] == "male"


def test_r12_cup_loads_study_focus_with_focus_tint():
    e, _ = engine()
    signed_in(e)
    out = lc(e.handle(m("object_detected", {"label": "cup", "track_id": 4, "bbox": [0, 0, 50, 80], "conf": 0.8})))
    d = out[-1]["data"]
    assert d["screen"] == "playlist" and d["content"]["playlist"] == "Study Focus"
    assert d["content"]["theme"]["tint"] == "focus"
    assert d["trigger"] == {"kind": "object", "value": "cup"}
    assert "Study Focus" in d["content"]["message"]          # says why the screen changed (heuristic H1)


def test_r12_object_lost_clears_tint():
    e, _ = engine()
    signed_in(e)
    e.handle(m("object_detected", {"label": "bottle", "track_id": 2, "bbox": [0, 0, 1, 1], "conf": 0.8}))
    out = lc(e.handle(m("object_lost", {"label": "bottle", "track_id": 2})))
    assert out[-1]["data"]["content"]["theme"]["tint"] is None


def test_r12_phone_pauses_after_2s():
    e, clock = engine()
    signed_in(e)
    assert not [o for o in lc(e.handle(m("object_detected", {"label": "cell phone", "track_id": 9, "bbox": [0, 0, 1, 1], "conf": 0.7}))) if o["data"]["action"] == "pause"]
    clock.advance(2.1)
    out = lc(e.tick())
    assert out[-1]["data"]["action"] == "pause"


def test_r13_happy_tint_and_suggestion():
    e, _ = engine()
    signed_in(e)
    out = lc(e.handle(m("emotion_changed", {"emotion": "happy", "confidence": 0.9})))
    d = out[-1]["data"]
    assert d["content"]["theme"]["tint"] == "happy"
    assert d["content"]["suggested"] == "Happy Moments"
    assert d["content"]["emotion"] == "happy"


def test_emotion_rate_limited():
    e, clock = engine()
    signed_in(e)
    e.handle(m("emotion_changed", {"emotion": "happy", "confidence": 0.9}))
    clock.advance(3)
    assert lc(e.handle(m("emotion_changed", {"emotion": "sad", "confidence": 0.9}))) == []
    clock.advance(7.5)
    out = lc(e.tick())
    assert out[-1]["data"]["content"]["theme"]["tint"] == "sad"


def test_r15_senior_scale():
    e, _ = engine()
    out = lc(e.handle(m("face_identified", {"user_id": "unknown", "score": 0.1, "gender": "male", "age_band": "senior", "estimated": True})))
    assert out[-1]["data"]["content"]["theme"]["scale"] == 1.25


def test_r16_object_circle_play_pause():
    e, _ = engine()
    signed_in(e)
    e.handle(m("ui_state", {"screen": "now_playing", "user_id": "U2", "playing": True, "undo_open": False}, "ui"))
    out = lc(e.handle(m("object_gesture", {"label": "bottle", "track_id": 2, "gesture": "circle", "score": 0.9})))
    assert out[-1]["data"]["action"] == "play_pause"
    assert out[-1]["data"]["trigger"] == {"kind": "object", "value": "bottle:circle"}


def test_face_confirms_bluetooth_user():
    e, _ = engine()
    signed_in(e)
    out = lc(e.handle(m("face_identified", {"user_id": "U2", "score": 0.7, "gender": "female", "age_band": "adult", "estimated": False})))
    assert out[-1]["data"]["content"]["identity"] == {"user_id": "U2", "face": True, "phone": True}



def test_profile_loaded_when_user_picked_in_the_ui():
    """Found in the end-to-end run: a user chosen on "Who's listening?" (ui_state) kept the neutral accent."""
    e, _ = engine()
    e.handle(m("ui_state", {"screen": "home", "user_id": "U2", "playing": False, "undo_open": False}, "ui"))
    out = lc(e.handle(m("object_detected", {"label": "cup", "track_id": 1, "bbox": [0, 0, 1, 1], "conf": 0.8})))
    assert out[-1]["data"]["content"]["theme"]["accent"] == "female"


if __name__ == "__main__":
    import sys
    import pytest
    sys.exit(pytest.main([__file__, "-q"]))
