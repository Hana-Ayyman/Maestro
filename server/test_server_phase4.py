"""Phase IV routing tests: the new camera, emotion, gaze and calibration messages.

Run:  python test_server_phase4.py
"""
import asyncio
import unittest

from test_server import ServerTest


class Phase4RoutingTest(ServerTest):
    async def test_object_detected_reaches_context_and_ui(self):
        await self.start()
        cam, ctx, ui = [await self.add(n) for n in ("gesture", "context", "ui")]
        await cam.send("object_detected", {"label": "cup", "track_id": 3, "bbox": [1, 2, 3, 4], "conf": 0.8})
        for f in (ctx, ui):
            got = await f.recv()
            self.assertEqual(got["type"], "object_detected")
            self.assertEqual(got["data"]["track_id"], 3)

    async def test_object_lost_and_object_gesture_routed(self):
        await self.start()
        cam, ctx = [await self.add(n) for n in ("gesture", "context")]
        await cam.send("object_gesture", {"label": "bottle", "track_id": 2, "gesture": "circle", "score": 0.9})
        await cam.send("object_lost", {"label": "bottle", "track_id": 2})
        self.assertEqual((await ctx.recv())["type"], "object_gesture")
        self.assertEqual((await ctx.recv())["type"], "object_lost")

    async def test_face_and_emotion_reach_context_and_ui(self):
        await self.start()
        cam, ctx, ui = [await self.add(n) for n in ("gesture", "context", "ui")]
        await cam.send("face_identified", {"user_id": "U2", "score": 0.6, "gender": "female",
                                           "age_band": "adult", "estimated": False})
        await cam.send("emotion_changed", {"emotion": "happy", "confidence": 0.9})
        for f in (ctx, ui):
            self.assertEqual((await f.recv())["type"], "face_identified")
            self.assertEqual((await f.recv())["type"], "emotion_changed")

    async def test_gaze_point_goes_to_ui_only(self):
        await self.start()
        cam, ctx, ui = [await self.add(n) for n in ("gesture", "context", "ui")]
        await cam.send("gaze_point", {"x": 700, "y": 300, "conf": 0.9})
        self.assertEqual((await ui.recv())["type"], "gaze_point")
        self.assertTrue(await ctx.silent())

    async def test_calibration_both_ways(self):
        await self.start()
        cam, ui = [await self.add(n) for n in ("gesture", "ui")]
        await ui.send("calibration", {"phase": "point", "x": 144, "y": 90})
        self.assertEqual((await cam.recv())["data"]["phase"], "point")
        await cam.send("calibration", {"phase": "result", "error_px": 38.5})
        self.assertEqual((await ui.recv())["data"]["error_px"], 38.5)

    async def test_enrollment_both_ways(self):
        await self.start()
        cam, ui, ctx = [await self.add(n) for n in ("gesture", "ui", "context")]
        await ui.send("enrollment", {"phase": "start", "user_id": "U1"})
        self.assertEqual((await cam.recv())["data"], {"phase": "start", "user_id": "U1"})
        await cam.send("enrollment", {"phase": "result", "ok": True, "user_id": "U1", "enrolled": ["U1"]})
        self.assertEqual((await ui.recv())["data"]["enrolled"], ["U1"])
        self.assertTrue(await ctx.silent())

    async def test_ui_state_also_reaches_camera_for_ar(self):
        await self.start()
        ui, ctx, cam = [await self.add(n) for n in ("ui", "context", "gesture")]
        await ui.send("ui_state", {"screen": "now_playing", "user_id": "U2", "playing": True, "undo_open": False,
                                   "track": {"title": "Glasshouse", "artist": "Kito & Rae", "playing": True}})
        self.assertEqual((await cam.recv())["data"]["track"]["title"], "Glasshouse")
        self.assertEqual((await ctx.recv())["type"], "ui_state")

    async def test_missing_required_field_dropped(self):
        await self.start()
        cam, ctx = [await self.add(n) for n in ("gesture", "context")]
        await cam.send("object_detected", {"label": "cup"})          # no track_id
        self.assertTrue(await ctx.silent())

    async def test_late_ui_gets_current_face_and_emotion(self):
        await self.start()
        cam = await self.add("gesture")
        await cam.send("face_identified", {"user_id": "U2", "score": 0.6, "gender": "female",
                                           "age_band": "adult", "estimated": False})
        await cam.send("emotion_changed", {"emotion": "sad", "confidence": 0.7})
        await asyncio.sleep(0.05)
        ui = await self.add("ui")
        kinds = {(await ui.recv())["type"] for _ in range(2)}
        self.assertEqual(kinds, {"face_identified", "emotion_changed"})


if __name__ == "__main__":
    unittest.main(verbosity=2)
