"""Live camera preview for the web app's tracking card.

The gesture module owns the webcam, so the browser cannot open it too. This
serves the annotated frames (skeleton, mode, hold ring) as an MJPEG stream
that the card shows in an <img>:  http://127.0.0.1:8766/stream
(/ping answers 204, so the card can tell when the module has stopped).

Bound to 127.0.0.1 only, so the camera is never visible to other machines.
Frames are only encoded while a browser is watching.
"""
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cv2

BOUNDARY = b"frame"


class FrameStream:
    def __init__(self, host="127.0.0.1", port=8766, width=480, quality=70, max_fps=20):
        self.address = (host, port)
        self.width, self.quality, self.min_gap = width, quality, 1.0 / max_fps
        self.viewers = 0
        self._jpeg = None
        self._seq = 0
        self._last = 0.0
        self._cond = threading.Condition()
        self._server = None

    def start(self):
        stream = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                path = self.path.split("?")[0]
                if path == "/ping":            # lets the card notice the module stopped
                    self.send_response(204)
                    self.end_headers()
                    return
                if path != "/stream":
                    self.send_error(404)
                    return
                self.send_response(200)
                self.send_header("Content-Type", f"multipart/x-mixed-replace; boundary={BOUNDARY.decode()}")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                with stream._cond:
                    stream.viewers += 1
                try:
                    seq = -1
                    while True:
                        jpeg, seq = stream.wait_frame(seq)
                        if jpeg is None:
                            continue
                        self.wfile.write(b"--" + BOUNDARY + b"\r\nContent-Type: image/jpeg\r\n"
                                         + f"Content-Length: {len(jpeg)}\r\n\r\n".encode() + jpeg + b"\r\n")
                except (BrokenPipeError, ConnectionError, OSError):
                    pass
                finally:
                    with stream._cond:
                        stream.viewers -= 1

        self._server = ThreadingHTTPServer(self.address, Handler)
        self._server.daemon_threads = True
        threading.Thread(target=self._server.serve_forever, daemon=True).start()
        return self

    def publish(self, frame):
        """Offer one BGR frame. Cheap when nobody is watching."""
        now = time.monotonic()
        if not self.viewers or now - self._last < self.min_gap:
            return
        self._last = now
        h, w = frame.shape[:2]
        if w > self.width:
            frame = cv2.resize(frame, (self.width, int(h * self.width / w)), interpolation=cv2.INTER_AREA)
        ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, self.quality])
        if ok:
            with self._cond:
                self._jpeg, self._seq = buf.tobytes(), self._seq + 1
                self._cond.notify_all()

    def wait_frame(self, seen, timeout=1.0):
        with self._cond:
            self._cond.wait_for(lambda: self._seq != seen, timeout)
            return self._jpeg, self._seq

    def close(self):
        if self._server:
            self._server.shutdown()
            self._server.server_close()
