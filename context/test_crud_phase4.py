from context_module import ContextEngine as Engine

from phase4_fakes import FakeBackend, FakeClock
from test_context_phase4 import lc, m, signed_in


def playing(e, song="s2", playlist="U2-chill"):
    e.handle(m("ui_state", {"screen": "now_playing", "user_id": "U2", "playing": True, "undo_open": False,
                            "track": {"id": song, "title": "T", "artist": "A", "playlist_id": playlist, "playing": True}}, "ui"))


def test_happy_5s_creates_happy_moments():
    b, clock = FakeBackend(), FakeClock(20)
    e = Engine(clock, b)
    signed_in(e)
    playing(e)
    e.handle(m("emotion_changed", {"emotion": "happy", "confidence": 0.9}))
    clock.advance(5.1)
    out = lc(e.tick())
    hm = next(p for p in b.playlists["U2"] if p["name"] == "Happy Moments")
    assert hm["songIds"] == ["s2"]
    toast = out[-1]["data"]["content"]
    assert toast["refresh"] is True and "Happy Moments" in toast["toast"]["text"]
    assert toast["toast"]["undo"] == {"op": "remove_song", "playlist_id": hm["id"], "song_id": "s2"}
    assert out[-1]["data"]["trigger"] == {"kind": "emotion", "value": "happy"}


def test_happy_only_once_per_song():
    b, clock = FakeBackend(), FakeClock(20)
    e = Engine(clock, b)
    signed_in(e)
    playing(e)
    e.handle(m("emotion_changed", {"emotion": "happy", "confidence": 0.9}))
    clock.advance(5.1)
    e.tick()
    clock.advance(10)
    e.tick()
    assert sum(1 for c in b.calls if c[0] == "add_song") == 1


def test_frown_skip_asks_before_removing():
    """Heuristic evaluation fix (H5 error prevention): the context asks, the user confirms."""
    b, clock = FakeBackend(), FakeClock(20)
    e = Engine(clock, b)
    signed_in(e)
    playing(e, "s2")
    e.handle(m("emotion_changed", {"emotion": "angry", "confidence": 0.8}))
    clock.advance(4)
    out = lc(e.handle(m("gesture_detected", {"gesture": "thumb_right", "mode": "hand"}, "gesture")))
    assert "s2" in next(p for p in b.playlists["U2"] if p["id"] == "U2-chill")["songIds"]   # nothing deleted yet
    confirm = out[-1]["data"]["content"]["confirm"]
    assert {k: confirm[k] for k in ("op", "playlist_id", "song_id")} == {"op": "remove_song", "playlist_id": "U2-chill", "song_id": "s2"}
    assert "Remove" in confirm["text"]
    assert out[-1]["data"]["action"] == "next_track"
    assert out[-1]["data"]["trigger"] == {"kind": "emotion", "value": "angry"}


def test_skip_after_10s_does_not_delete():
    b, clock = FakeBackend(), FakeClock(20)
    e = Engine(clock, b)
    signed_in(e)
    playing(e, "s2")
    e.handle(m("emotion_changed", {"emotion": "angry", "confidence": 0.8}))
    clock.advance(12)
    out = lc(e.handle(m("gesture_detected", {"gesture": "thumb_right", "mode": "hand"}, "gesture")))
    assert "s2" in b.playlists["U2"][0]["songIds"]
    assert "confirm" not in out[-1]["data"]["content"]


def test_frown_skip_without_backend_does_not_ask():
    e = Engine(FakeClock(20), None)
    signed_in(e)
    playing(e, "s2")
    e.handle(m("emotion_changed", {"emotion": "angry", "confidence": 0.8}))
    out = lc(e.handle(m("gesture_detected", {"gesture": "thumb_right", "mode": "hand"}, "gesture")))
    assert out[-1]["data"]["action"] == "next_track" and "confirm" not in out[-1]["data"]["content"]


def test_time_band_change_refreshes_mix():
    b, clock = FakeBackend(), FakeClock(17, 59)
    e = Engine(clock, b)
    signed_in(e)
    clock.advance(120)  # 18:01 → evening
    out = lc(e.tick())
    mix = next(p for p in b.playlists["U2"] if p["id"] == "U2-daily-mix-1")
    assert mix["name"] == "Evening Mix"
    assert mix["songIds"] == [f"calm-{i}" for i in range(8)]
    assert out[-1]["data"]["content"]["theme"]["base"] == "evening"
    assert out[-1]["data"]["trigger"] == {"kind": "time", "value": "evening"}


def test_guest_wiped_after_face_gone_20s():
    b, clock = FakeBackend(), FakeClock(20)
    e = Engine(clock, b)
    e.handle(m("face_identified", {"user_id": "unknown", "score": 0.1, "gender": "male", "age_band": "adult", "estimated": True}))
    e.handle(m("face_lost", {"user_id": "unknown"}))
    clock.advance(20.5)
    out = lc(e.tick())
    assert ("wipe_guest",) in b.calls
    assert out[-1]["data"]["screen"] == "users" and out[-1]["data"]["user_id"] is None


def test_crud_skipped_when_backend_down():
    b, clock = FakeBackend(down=True), FakeClock(20)
    e = Engine(clock, b)
    signed_in(e)
    playing(e)
    e.handle(m("emotion_changed", {"emotion": "happy", "confidence": 0.9}))
    clock.advance(5.1)
    out = lc(e.tick())  # must not raise
    assert all("toast" not in o["data"]["content"] for o in out)


if __name__ == "__main__":
    import sys
    import pytest
    sys.exit(pytest.main([__file__, "-q"]))
