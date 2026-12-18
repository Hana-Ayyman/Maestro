"""Offline test for video_stream.py: a fake frame comes out as an MJPEG part.

Run:  python test_video_stream.py
"""
import json
import socket
import threading
import time
import unittest

import numpy as np

import cv2

from video_stream import ArOverlay, CameraReader, FrameStream, VirtualCam


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class StreamTest(unittest.TestCase):
    def test_frame_reaches_viewer_as_jpeg(self):
        stream = FrameStream(port=free_port(), width=320).start()
        try:
            frame = np.full((480, 640, 3), 120, np.uint8)
            stop = threading.Event()

            def feed():
                while not stop.is_set():
                    stream.publish(frame)
                    time.sleep(0.02)

            threading.Thread(target=feed, daemon=True).start()
            with socket.create_connection(stream.address, timeout=3) as s:
                s.sendall(b"GET /stream HTTP/1.1\r\nHost: x\r\n\r\n")
                data = b""
                while b"\xff\xd9" not in data and len(data) < 200_000:
                    data += s.recv(65536)
            stop.set()
            self.assertIn(b"multipart/x-mixed-replace", data)
            self.assertIn(b"Content-Type: image/jpeg", data)
            self.assertIn(b"\xff\xd8", data)                 # JPEG start marker
        finally:
            stream.close()

    def test_ping(self):
        stream = FrameStream(port=free_port()).start()
        try:
            with socket.create_connection(stream.address, timeout=3) as s:
                s.sendall(b"GET /ping HTTP/1.1\r\nHost: x\r\n\r\n")
                self.assertTrue(s.recv(100).startswith(b"HTTP/1.0 204"))
        finally:
            stream.close()

    def test_nothing_encoded_without_viewers(self):
        stream = FrameStream(port=free_port())
        stream.publish(np.zeros((480, 640, 3), np.uint8))
        self.assertIsNone(stream._jpeg)


class FakeCamera:
    """Delivers numbered frames at 30 fps, then fails."""

    def __init__(self, frames=30):
        self.left = frames
        self.n = 0

    def set(self, *args):
        return True

    def read(self):
        if self.left == 0:
            return False, None
        time.sleep(1 / 30)
        self.left -= 1
        self.n += 1
        return True, np.full((4, 4, 3), self.n, np.uint8)


class CameraReaderTest(unittest.TestCase):
    def test_slow_processing_gets_newest_frame_and_preview_gets_all(self):
        previewed = []
        cam = CameraReader(FakeCamera(30), on_frame=lambda f: previewed.append(int(f[0, 0, 0]))).start()
        processed, seq = [], 0
        while True:
            frame, seq = cam.next_frame(seq)
            if frame is None:
                break
            processed.append(int(frame[0, 0, 0]))
            time.sleep(0.1)                                   # MediaPipe is slower than the camera
        self.assertTrue(cam.failed)
        self.assertEqual(previewed, list(range(1, 31)))       # the preview saw every frame
        self.assertLess(len(processed), 15)                   # processing skipped the backlog
        self.assertGreaterEqual(processed[-1], 28)            # and stayed on the newest frames


class StateTest(unittest.TestCase):
    """GET /state: what is playing, for the Unity / Vuforia scene."""

    def get_state(self, stream):
        with socket.create_connection(stream.address, timeout=3) as s:
            s.sendall(b"GET /state HTTP/1.1\r\nHost: x\r\n\r\n")
            data = b""
            while True:
                chunk = s.recv(65536)
                if not chunk:
                    break
                data += chunk
        head, body = data.split(b"\r\n\r\n", 1)
        self.assertIn(b"application/json", head)
        return json.loads(body.decode("utf-8"))

    def test_state_without_track(self):
        stream = FrameStream(port=free_port()).start()
        try:
            self.assertEqual(self.get_state(stream), {"playing": False, "title": "", "artist": ""})
            stream.set_track(None)
            self.assertEqual(self.get_state(stream), {"playing": False, "title": "", "artist": ""})
        finally:
            stream.close()

    def test_state_with_track(self):
        stream = FrameStream(port=free_port()).start()
        try:
            stream.set_track({"title": 'Snow "Drift" \u00e9', "artist": "Maestro", "playing": True, "id": "s4"})
            self.assertEqual(self.get_state(stream), {"playing": True, "title": 'Snow "Drift" \u00e9', "artist": "Maestro"})
        finally:
            stream.close()


def overlay_png(w=64, h=48, box=(10, 10, 30, 30), bgr=(0, 0, 255)):
    """A transparent image with one opaque box, as the Unity scene sends it."""
    img = np.zeros((h, w, 4), np.uint8)
    x0, y0, x1, y1 = box
    img[y0:y1, x0:x1] = (*bgr, 255)
    return cv2.imencode(".png", img)[1].tobytes()


class ArOverlayTest(unittest.TestCase):
    """The Unity / Vuforia scene's objects, drawn into the camera preview."""

    def test_objects_are_drawn_where_they_are_and_nowhere_else(self):
        ov = ArOverlay()
        self.assertTrue(ov.set_png(overlay_png(), now=10.0))
        frame = np.full((48, 64, 3), 100, np.uint8)
        ov.draw(frame, now=10.1)
        self.assertEqual(frame[20, 20].tolist(), [0, 0, 255])      # inside the box: the object
        self.assertEqual(frame[5, 5].tolist(), [100, 100, 100])    # outside: the camera picture
        self.assertEqual(frame[20, 50].tolist(), [100, 100, 100])

    def test_half_transparent_edge_blends(self):
        img = np.zeros((48, 64, 4), np.uint8)
        img[10:30, 10:30] = (0, 0, 100, 128)                       # premultiplied red, half covered
        ov = ArOverlay()
        ov.set_png(cv2.imencode(".png", img)[1].tobytes(), now=0.0)
        frame = np.full((48, 64, 3), 100, np.uint8)
        ov.draw(frame, now=0.0)
        b, g, r = frame[20, 20].tolist()
        self.assertTrue(48 <= b <= 52 and 48 <= g <= 52 and 148 <= r <= 152, (b, g, r))

    def test_stale_overlay_is_not_drawn(self):
        ov = ArOverlay()
        ov.set_png(overlay_png(), now=10.0)
        frame = np.full((48, 64, 3), 100, np.uint8)
        ov.draw(frame, now=10.0 + ArOverlay.MAX_AGE + 0.1)         # Unity stopped sending
        self.assertEqual(frame[20, 20].tolist(), [100, 100, 100])

    def test_other_size_is_scaled_to_the_frame(self):
        ov = ArOverlay()
        ov.set_png(overlay_png(w=32, h=24, box=(5, 5, 15, 15)), now=0.0)
        frame = np.full((48, 64, 3), 100, np.uint8)
        ov.draw(frame, now=0.0)
        self.assertEqual(frame[20, 20].tolist(), [0, 0, 255])
        self.assertEqual(frame[40, 50].tolist(), [100, 100, 100])

    def test_bad_or_empty_images_are_ignored(self):
        ov = ArOverlay()
        self.assertFalse(ov.set_png(b"not a png", now=0.0))
        self.assertFalse(ov.set_png(cv2.imencode(".png", np.zeros((8, 8, 3), np.uint8))[1].tobytes(), now=0.0))  # no alpha
        self.assertTrue(ov.set_png(overlay_png(box=(0, 0, 0, 0)), now=0.0))     # fully transparent: nothing to draw
        frame = np.full((48, 64, 3), 100, np.uint8)
        ov.draw(frame, now=0.0)
        self.assertTrue((frame == 100).all())

    def post(self, stream, body, headers=b"Content-Type: image/png\r\n"):
        with socket.create_connection(stream.address, timeout=3) as s:
            s.sendall(b"POST /overlay HTTP/1.1\r\nHost: x\r\n" + headers
                      + f"Content-Length: {len(body)}\r\n\r\n".encode() + body)
            return s.recv(200)

    def test_oversized_picture_is_refused_before_decoding(self):
        png = bytearray(overlay_png())
        png[16:20] = (50_000).to_bytes(4, "big")                 # header claims 50 000 px wide
        self.assertFalse(ArOverlay().set_png(bytes(png), now=0.0))
        self.assertFalse(ArOverlay().set_png(overlay_png(w=ArOverlay.MAX_SIDE + 1, h=8, box=(0, 0, 4, 4)), now=0.0))

    def test_post_from_a_web_page_is_refused(self):
        stream = FrameStream(port=free_port()).start()
        try:
            # a browser page posting here sends Origin; a form post cannot send image/png
            self.assertTrue(self.post(stream, overlay_png(), b"Content-Type: image/png\r\nOrigin: http://evil.example\r\n").startswith(b"HTTP/1.0 403"))
            self.assertTrue(self.post(stream, overlay_png(), b"Content-Type: text/plain\r\n").startswith(b"HTTP/1.0 403"))
            frame = np.full((48, 64, 3), 100, np.uint8)
            stream.ar_overlay.draw(frame)
            self.assertTrue((frame == 100).all())
        finally:
            stream.close()

    def test_post_overlay_reaches_the_preview(self):
        stream = FrameStream(port=free_port()).start()
        try:
            self.assertTrue(self.post(stream, overlay_png()).startswith(b"HTTP/1.0 204"))
            frame = np.full((48, 64, 3), 100, np.uint8)
            stream.ar_overlay.draw(frame)
            self.assertEqual(frame[20, 20].tolist(), [0, 0, 255])
            self.assertTrue(self.post(stream, b"junk").startswith(b"HTTP/1.0 400"))
        finally:
            stream.close()

    def test_state_reports_the_frame_size(self):
        stream = FrameStream(port=free_port())
        stream.frame_size = (640, 480)
        self.assertEqual(json.loads(stream.state_json()), {"playing": False, "title": "", "artist": "", "width": 640, "height": 480})


class FakeVirtualCamera:
    def __init__(self, fail_after=None):
        self.frames, self.fail_after, self.closed = [], fail_after, False

    def send(self, frame):
        if self.fail_after is not None and len(self.frames) >= self.fail_after:
            raise RuntimeError("device gone")
        self.frames.append(frame)

    def close(self):
        self.closed = True


class VirtualCamTest(unittest.TestCase):
    def test_sends_raw_frames_at_the_frame_size(self):
        made, fake = [], FakeVirtualCamera()
        cam = VirtualCam(factory=lambda w, h, fps: made.append((w, h, fps)) or fake, log=lambda m: None)
        frame = np.zeros((480, 640, 3), np.uint8)
        frame[:, :10] = 255                                   # left edge marked: must stay on the left
        cam.send(frame)
        cam.send(frame)
        self.assertEqual(made, [(640, 480, 30)])              # opened once, on the first frame
        self.assertEqual(len(fake.frames), 2)
        self.assertEqual(int(fake.frames[0][0, 0, 0]), 255)   # not mirrored
        cam.close()
        self.assertTrue(fake.closed)

    def test_missing_driver_logs_once_and_never_raises(self):
        calls, lines = [], []

        def factory(w, h, fps):
            calls.append(1)
            raise RuntimeError("no virtual camera driver")

        cam = VirtualCam(factory=factory, log=lines.append)
        for _ in range(3):
            cam.send(np.zeros((4, 4, 3), np.uint8))
        self.assertEqual(len(calls), 1)                       # not retried on every frame
        self.assertEqual(len(lines), 1)
        cam.close()

    def test_failure_while_sending_turns_it_off(self):
        fake, lines = FakeVirtualCamera(fail_after=1), []
        cam = VirtualCam(factory=lambda w, h, fps: fake, log=lines.append)
        for _ in range(3):
            cam.send(np.zeros((4, 4, 3), np.uint8))
        self.assertEqual(len(fake.frames), 1)
        self.assertEqual(len(lines), 1)

    def test_frame_after_close_does_not_reopen_the_device(self):
        made = []
        cam = VirtualCam(factory=lambda w, h, fps: made.append(1) or FakeVirtualCamera(), log=lambda m: None)
        cam.send(np.zeros((4, 4, 3), np.uint8))
        cam.close()
        cam.send(np.zeros((4, 4, 3), np.uint8))               # a late frame from the camera thread
        self.assertEqual(len(made), 1)

    def test_changed_frame_size_turns_it_off(self):
        fake = FakeVirtualCamera()
        cam = VirtualCam(factory=lambda w, h, fps: fake, log=lambda m: None)
        cam.send(np.zeros((4, 4, 3), np.uint8))
        cam.send(np.zeros((8, 8, 3), np.uint8))
        self.assertEqual(len(fake.frames), 1)


if __name__ == "__main__":
    unittest.main(verbosity=1)
