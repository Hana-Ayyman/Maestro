"""Offline tests for server.py: fake modules connect and we check the routing.

Run:  python test_server.py
"""
import asyncio
import json
import time
import unittest

import server as S


class Fake:
    """A pretend module (gesture / bluetooth / context / ui)."""

    def __init__(self, name):
        self.name = name

    async def connect(self, port, hello=True):
        self.reader, self.writer = await asyncio.open_connection("127.0.0.1", port)
        if hello:
            await self.send("hello", {"module": self.name, "version": 1})
        return self

    async def send(self, kind, data):
        msg = {"type": kind, "source": self.name, "ts": time.time(), "data": data}
        self.writer.write((json.dumps(msg) + "\n").encode())
        await self.writer.drain()

    async def recv(self, timeout=1.0):
        line = await asyncio.wait_for(self.reader.readline(), timeout)
        return json.loads(line)

    async def silent(self, timeout=0.2):
        try:
            await asyncio.wait_for(self.reader.readline(), timeout)
        except asyncio.TimeoutError:
            return True
        return False

    def close(self):
        self.writer.close()


class ServerTest(unittest.IsolatedAsyncioTestCase):
    async def start(self, fallback=True):
        self.srv, self.tcp = await S.start("127.0.0.1", 0, fallback)
        self.port = self.tcp.sockets[0].getsockname()[1]
        self.fakes = []

    async def add(self, name, **kw):
        f = await Fake(name).connect(self.port, **kw)
        self.fakes.append(f)
        await asyncio.sleep(0.05)
        return f

    async def asyncTearDown(self):
        for f in self.fakes:
            f.close()
        self.tcp.close()
        await self.tcp.wait_closed()

    async def test_full_chain(self):
        await self.start()
        gesture, bt, ctx, ui = [await self.add(n) for n in ("gesture", "bluetooth", "context", "ui")]

        await bt.send("user_discovered", {"user_id": "U3", "device_address": "AA:BB:CC:DD:EE:FF"})
        self.assertEqual((await ctx.recv())["type"], "user_discovered")
        self.assertEqual((await ui.recv())["type"], "user_discovered")

        await gesture.send("gesture_detected", {"gesture": "thumb_right", "mode": "hand"})
        got = await ctx.recv()
        self.assertEqual(got["data"]["gesture"], "thumb_right")
        self.assertEqual(got["data"]["user_id"], "U3")          # server added the user
        self.assertTrue(await ui.silent())                       # UI does not get raw gestures

        await ctx.send("load_content", {"screen": "now_playing", "action": "next_track"})
        self.assertEqual((await ui.recv())["data"]["action"], "next_track")

        await ui.send("set_mode", {"mode": "maestro"})
        self.assertEqual((await gesture.recv())["data"]["mode"], "maestro")

    async def test_user_lost_clears_user(self):
        await self.start()
        gesture, bt, ctx = [await self.add(n) for n in ("gesture", "bluetooth", "context")]
        await bt.send("user_discovered", {"user_id": "U1", "device_address": "a"})
        await bt.send("user_discovered", {"user_id": "U2", "device_address": "b"})
        await bt.send("user_lost", {"user_id": "U2"})
        await ctx.recv(); await ctx.recv(); await ctx.recv()
        await gesture.send("gesture_detected", {"gesture": "fist", "mode": "hand"})
        self.assertEqual((await ctx.recv())["data"]["user_id"], "U1")   # falls back to U1
        await bt.send("user_lost", {"user_id": "U1"})
        await ctx.recv()
        await gesture.send("gesture_detected", {"gesture": "fist", "mode": "hand"})
        self.assertIsNone((await ctx.recv())["data"]["user_id"])

    async def test_fallback_when_no_context(self):
        await self.start()
        gesture, ui = [await self.add(n) for n in ("gesture", "ui")]
        await gesture.send("gesture_detected", {"gesture": "circle", "mode": "maestro", "score": 0.6})
        got = await ui.recv()
        self.assertEqual(got["type"], "load_content")
        self.assertEqual(got["data"]["action"], "play_pause")

    async def test_no_fallback_flag(self):
        await self.start(fallback=False)
        gesture, ui = [await self.add(n) for n in ("gesture", "ui")]
        await gesture.send("gesture_detected", {"gesture": "circle", "mode": "maestro"})
        self.assertTrue(await ui.silent())

    async def test_late_ui_gets_state(self):
        await self.start()
        gesture, bt = [await self.add(n) for n in ("gesture", "bluetooth")]
        await gesture.send("mode_changed", {"mode": "maestro"})
        await bt.send("user_discovered", {"user_id": "U3", "device_address": "a"})
        await asyncio.sleep(0.05)
        ui = await self.add("ui")
        types = {(await ui.recv())["type"], (await ui.recv())["type"]}
        self.assertEqual(types, {"mode_changed", "user_discovered"})

    async def test_bad_input_is_ignored(self):
        await self.start()
        gesture, ctx = [await self.add(n) for n in ("gesture", "context")]
        gesture.writer.write(b"this is not json\n")
        gesture.writer.write(b'{"type": "nope", "source": "gesture", "ts": 1, "data": {}}\n')
        gesture.writer.write(b'{"type": "gesture_detected", "source": "gesture", "ts": 1, "data": {}}\n')
        await gesture.writer.drain()
        await gesture.send("gesture_detected", {"gesture": "fist", "mode": "hand"})   # still works
        self.assertEqual((await ctx.recv())["data"]["gesture"], "fist")

    async def test_wrong_source_dropped(self):
        await self.start()
        ui, ctx = [await self.add(n) for n in ("ui", "context")]
        await ui.send("gesture_detected", {"gesture": "fist", "mode": "hand"})   # UI cannot fake gestures
        self.assertTrue(await ctx.silent())

    async def test_presence_reaches_ui(self):
        """context-rules.md section 6.3: the UI gets presence_changed for the tracking card."""
        await self.start()
        gesture, ctx, ui = [await self.add(n) for n in ("gesture", "context", "ui")]
        await gesture.send("presence_changed", {"present": False})
        self.assertEqual((await ctx.recv())["type"], "presence_changed")
        got = await ui.recv()
        self.assertEqual(got["type"], "presence_changed")
        self.assertEqual(got["data"]["present"], False)

    async def test_ui_state_routed_to_context(self):
        await self.start()
        ui, ctx = [await self.add(n) for n in ("ui", "context")]
        await ui.send("ui_state", {"screen": "home", "user_id": "U3", "playing": True, "undo_open": False})
        got = await ctx.recv()
        self.assertEqual(got["type"], "ui_state")
        self.assertEqual(got["data"]["screen"], "home")
        self.assertEqual(got["data"]["playing"], True)

    async def test_reconnect_replaces_old(self):
        await self.start()
        await self.add("ui")
        ui2 = await self.add("ui")
        ctx = await self.add("context")
        await ctx.send("load_content", {"screen": "home"})
        self.assertEqual((await ui2.recv())["data"]["screen"], "home")


if __name__ == "__main__":
    unittest.main(verbosity=2)
