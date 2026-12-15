import threading
import time

import numpy as np

from vision.pipeline import Pipeline


class Stage:
    def __init__(self, name, out=(), fail=False):
        self.name, self.out, self.fail = name, list(out), fail
        self.seen_shared = None
        self.drawn = None

    def process(self, frame, now, shared):
        if self.fail:
            raise RuntimeError("boom")
        self.seen_shared = dict(shared)
        shared[self.name] = True
        return self.out

    def draw(self, frame, shared, mirror=False):
        self.drawn = mirror


class Replier(Stage):
    def on_message(self, msg):
        return [("calibration", {"phase": "result", "error_px": 12.0})] if msg["type"] == "calibration" else []


def test_messages_from_every_stage_are_sent_in_order():
    sent = []
    p = Pipeline([Stage("a", [("object_detected", {"x": 1})]), Stage("b", [("emotion_changed", {"emotion": "happy"})])],
                 lambda t, d: sent.append((t, d)))
    p.process(np.zeros((4, 4, 3), np.uint8), 0.0)
    assert sent == [("object_detected", {"x": 1}), ("emotion_changed", {"emotion": "happy"})]


def test_a_failing_stage_does_not_stop_the_others():
    sent = []
    good = Stage("b", [("face_lost", {"user_id": "U2"})])
    p = Pipeline([Stage("a", fail=True), good], lambda t, d: sent.append(t))
    p.process(None, 0.0)
    p.process(None, 0.1)
    assert sent == ["face_lost", "face_lost"]


def test_later_stages_see_earlier_results_and_the_hand():
    a, b = Stage("a"), Stage("b")
    p = Pipeline([a, b], lambda t, d: None)
    p.hand_px = [(1, 2)] * 21
    p.process(None, 0.0)
    assert b.seen_shared["a"] is True and b.seen_shared["hand_px"] == [(1, 2)] * 21


def test_on_message_replies_are_sent():
    sent = []
    p = Pipeline([Stage("a"), Replier("g")], lambda t, d: sent.append((t, d)))
    p.on_message({"type": "calibration", "data": {"phase": "done"}})
    assert sent == [("calibration", {"phase": "result", "error_px": 12.0})]


def test_draw_passes_mirror():
    s = Stage("a")
    p = Pipeline([s], lambda t, d: None)
    p.process(None, 0.0)
    p.draw(np.zeros((4, 4, 3), np.uint8))
    assert s.drawn is True


class FakeCamera:
    """CameraReader-like: next_frame(seq) -> (frame, seq)."""

    def __init__(self):
        self.failed = False
        self.n = 0

    def next_frame(self, seq, timeout=0.5):
        time.sleep(0.01)
        self.n += 1
        return np.zeros((2, 2, 3), np.uint8), self.n


def test_runs_on_its_own_thread_until_stopped():
    calls = []
    s = Stage("a")
    s.process = lambda frame, now, shared: calls.append(now) or []
    p = Pipeline([s], lambda t, d: None)
    p.start(FakeCamera())
    time.sleep(0.2)
    p.stop()
    n = len(calls)
    time.sleep(0.1)
    assert n >= 5 and len(calls) == n


if __name__ == "__main__":
    import sys
    import pytest
    sys.exit(pytest.main([__file__, "-q"]))
