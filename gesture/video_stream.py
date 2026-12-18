"""Live camera preview for the web app's tracking card.

The gesture module owns the webcam, so the browser cannot open it too. This
serves the annotated frames (skeleton, mode, hold ring) as an MJPEG stream
that the card shows in an <img>:  http://127.0.0.1:8766/stream
(/ping answers 204, so the card can tell when the module has stopped).

Bound to 127.0.0.1 only, so the camera is never visible to other machines.
Frames are only encoded while a browser is watching.

CameraReader reads the webcam on its own thread, so MediaPipe always works
on the newest frame and the preview keeps camera speed while it does.

For the Unity / Vuforia AR scene (unity/README.md), which cannot open the webcam
either: VirtualCam republishes the raw frames as a virtual camera, and
/state says what is playing ({"playing", "title", "artist"}) and the camera frame size.
The scene sends its rendered objects back (POST /overlay, a transparent PNG the size of
the camera frame) and ArOverlay draws them into the preview, so the AR objects appear in
the web app's camera card.
"""
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cv2
import numpy as np

BOUNDARY = b"frame"


class CameraReader:
    """Reads frames as fast as the camera delivers them and keeps only the newest.

    on_frame(frame) is called on the reader thread for every frame (used for
    the preview). next_frame() hands the processing loop the newest frame it
    has not seen yet, so a slow MediaPipe step never builds up a backlog.
    """

    def __init__(self, cap, on_frame=None):
        self.cap, self.on_frame = cap, on_frame
        self.failed = False
        self._frame, self._seq = None, 0
        self._cond = threading.Condition()
        self._running = False
        try:
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)   # ask the driver not to queue old frames
        except Exception:
            pass

    def start(self):
        self._running = True
        threading.Thread(target=self._loop, daemon=True).start()
        return self

    def _loop(self):
        while self._running:
            ok, frame = self.cap.read()
            if not ok:
                with self._cond:
                    self.failed = True
                    self._cond.notify_all()
                return
            with self._cond:
                self._frame, self._seq = frame, self._seq + 1
                self._cond.notify_all()
            if self.on_frame:
                try:
                    self.on_frame(frame)
                except Exception as e:          # a drawing bug must not stop the camera
                    print(f"preview error: {e}")

    def next_frame(self, seen, timeout=1.0):
        """(frame, seq) for the newest frame after `seen`, or (None, seen) on timeout / failure."""
        with self._cond:
            self._cond.wait_for(lambda: self._seq != seen or self.failed, timeout)
            if self._seq == seen:
                return None, seen
            return self._frame, self._seq

    def stop(self):
        self._running = False


class VirtualCam:
    """Republishes the raw camera frames (not mirrored, nothing drawn) as a virtual camera.

    Opens on the first frame, at that frame's size. If there is no virtual camera driver,
    or the device fails later, it turns itself off with one line: Maestro runs without it.
    """

    def __init__(self, fps=30, factory=None, log=print):
        self.fps, self.factory, self.log = fps, factory or _open_virtual_camera, log
        self._cam, self._size, self._off = None, None, False

    def send(self, frame):
        if self._off:
            return
        try:
            h, w = frame.shape[:2]
            if self._cam is None:
                self._cam, self._size = self.factory(w, h, self.fps), (w, h)
            elif (w, h) != self._size:
                raise ValueError(f"frame size changed from {self._size} to {(w, h)}")
            self._cam.send(frame)
        except Exception as e:
            self._off = True
            self.log(f"virtual camera OFF ({e}). For Vuforia: install OBS Studio and "
                     "pip install pyvirtualcam (see unity/README.md)")

    def close(self):
        self._off = True                # first: a late frame from the camera thread must not reopen it
        if self._cam is not None:
            try:
                self._cam.close()
            except Exception:
                pass
            self._cam = None


def _open_virtual_camera(width, height, fps):
    import pyvirtualcam                 # optional: only the Vuforia scene needs it
    return pyvirtualcam.Camera(width=width, height=height, fps=fps, fmt=pyvirtualcam.PixelFormat.BGR)


NO_TRACK = {"playing": False, "title": "", "artist": ""}


class ArOverlay:
    """The AR objects rendered by the Unity / Vuforia scene, drawn over a camera frame.

    Unity sends a PNG with a transparent background, in the raw (unmirrored) camera frame's
    geometry, colours premultiplied by alpha. It is only drawn while it is fresh: when the
    scene stops sending (no card in view, Unity closed), the objects disappear.
    """
    MAX_AGE = 0.4              # seconds
    MAX_BYTES = 4_000_000
    MAX_SIDE = 4096            # pixels; checked in the PNG header, before anything is decoded

    def __init__(self):
        self._latest = None    # (bgr float32, 1 - alpha float32, (x0, y0, x1, y1), (w, h), time)

    def set_png(self, data, now=None):
        """Take one overlay image. False if it is not a PNG with an alpha channel."""
        # A small PNG can declare a huge picture: read the size from its header first.
        if not data or len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
            return False
        width, height = int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
        if not (0 < width <= self.MAX_SIDE and 0 < height <= self.MAX_SIDE):
            return False
        img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_UNCHANGED)
        if img is None or img.ndim != 3 or img.shape[2] != 4:
            return False
        now = time.monotonic() if now is None else now
        ys, xs = np.nonzero(img[:, :, 3])
        if not len(xs):                                   # nothing in view
            self._latest = None
            return True
        x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
        part = img[y0:y1, x0:x1].astype(np.float32)
        keep = 1.0 - part[:, :, 3:4] / 255.0              # how much camera picture shows through
        self._latest = (part[:, :, :3], keep, (x0, y0, x1, y1), (img.shape[1], img.shape[0]), now)
        return True

    def draw(self, frame, now=None):
        """Draw the objects onto frame (BGR, in place)."""
        latest = self._latest
        now = time.monotonic() if now is None else now
        if latest is None or now - latest[4] > self.MAX_AGE:
            return
        bgr, keep, (x0, y0, x1, y1), (w, h), _ = latest
        fh, fw = frame.shape[:2]
        if (w, h) != (fw, fh):                            # sent at another size: scale to the frame
            sx, sy = fw / w, fh / h
            x0, y0, x1, y1 = int(x0 * sx), int(y0 * sy), max(int(x1 * sx), int(x0 * sx) + 1), max(int(y1 * sy), int(y0 * sy) + 1)
            x1, y1 = min(x1, fw), min(y1, fh)
            bgr = cv2.resize(bgr, (x1 - x0, y1 - y0), interpolation=cv2.INTER_LINEAR)
            keep = cv2.resize(keep, (x1 - x0, y1 - y0), interpolation=cv2.INTER_LINEAR)[:, :, None]
        region = frame[y0:y1, x0:x1]
        region[:] = np.clip(bgr + region * keep, 0, 255).astype(np.uint8)


class FrameStream:
    # max_fps is only a safety cap. Keep it well above the camera rate: a cap equal to it
    # drops every frame that arrives a millisecond early, which halves the preview.
    def __init__(self, host="127.0.0.1", port=8766, width=480, quality=70, max_fps=60):
        self.address = (host, port)
        self.width, self.quality, self.min_gap = width, quality, 1.0 / max_fps
        self.viewers = 0
        self.state = dict(NO_TRACK)       # served at /state
        self.frame_size = None            # (width, height) of the camera frames, once known
        self.ar_overlay = ArOverlay()     # filled by POST /overlay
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
                if path == "/state":           # what is playing, for the Unity scene
                    body = stream.state_json().encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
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

            def do_POST(self):             # the Unity scene's rendered objects
                try:
                    length = int(self.headers.get("Content-Length") or 0)
                except ValueError:
                    length = 0
                # Only the Unity scene posts here. A web page open in a browser on this PC must
                # not be able to: its requests carry Origin, and it cannot send image/png
                # without a preflight this server never answers.
                if self.headers.get("Origin") or self.headers.get("Content-Type") != "image/png":
                    self.send_response(403)
                    self.end_headers()
                    return
                ok = (self.path.split("?")[0] == "/overlay" and 0 < length <= ArOverlay.MAX_BYTES
                      and stream.ar_overlay.set_png(self.rfile.read(length)))
                self.send_response(204 if ok else 400)
                self.end_headers()

        self._server = ThreadingHTTPServer(self.address, Handler)
        self._server.daemon_threads = True
        threading.Thread(target=self._server.serve_forever, daemon=True).start()
        return self

    def set_track(self, track):
        """The web app's current track (ui_state), or None."""
        self.state = {"playing": bool(track.get("playing")), "title": str(track.get("title") or ""),
                      "artist": str(track.get("artist") or "")} if track else dict(NO_TRACK)

    def state_json(self):
        state = dict(self.state)
        if self.frame_size:
            state["width"], state["height"] = self.frame_size
        return json.dumps(state)

    def ready(self):
        """True when a frame would be sent now, so the caller can skip drawing one."""
        return bool(self.viewers) and time.monotonic() - self._last >= self.min_gap

    def publish(self, frame):
        """Offer one BGR frame. Cheap when nobody is watching."""
        if not self.ready():
            return
        self._last = time.monotonic()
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
