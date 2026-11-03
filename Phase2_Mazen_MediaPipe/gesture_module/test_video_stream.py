"""Offline test for video_stream.py: a fake frame comes out as an MJPEG part.

Run:  python test_video_stream.py
"""
import socket
import threading
import time
import unittest

import numpy as np

from video_stream import CameraReader, FrameStream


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


if __name__ == "__main__":
    unittest.main(verbosity=1)
