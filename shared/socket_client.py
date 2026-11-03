"""Socket client the gesture module uses to talk to the Maestro server.

Protocol (see docs/message-format.json): TCP, one JSON object per line.
The client keeps reconnecting in the background, so the camera loop never
blocks on the network. Messages sent while disconnected are dropped on
purpose - a gesture from 10 seconds ago should not fire when the server
comes back.
"""
import json
import socket
import threading
import time

PROTOCOL_VERSION = 1


def make_message(msg_type, source, data, ts=None):
    return {"type": msg_type, "source": source, "ts": ts or time.time(), "data": data}


class MaestroClient:
    def __init__(self, host="127.0.0.1", port=65434, module="gesture", on_message=None, retry_every=2.0):
        self.host, self.port, self.module = host, port, module
        self.on_message = on_message
        self.retry_every = retry_every
        self._sock = None
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    @property
    def connected(self):
        return self._sock is not None

    def start(self):
        self._thread.start()
        return self

    def send(self, msg_type, data):
        line = (json.dumps(make_message(msg_type, self.module, data)) + "\n").encode("utf-8")
        with self._lock:
            if self._sock is None:
                return False
            try:
                self._sock.sendall(line)
                return True
            except OSError:
                self._drop()
                return False

    def close(self):
        self._stop.set()
        with self._lock:
            self._drop()

    def _drop(self):
        if self._sock is not None:
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None

    def _run(self):
        while not self._stop.is_set():
            try:
                sock = socket.create_connection((self.host, self.port), timeout=3)
                sock.settimeout(None)
            except OSError:
                self._stop.wait(self.retry_every)
                continue
            with self._lock:
                self._sock = sock
            self.send("hello", {"module": self.module, "version": PROTOCOL_VERSION})
            self._read(sock)
            with self._lock:
                if self._sock is sock:
                    self._drop()

    def _read(self, sock):
        buffer = b""
        while not self._stop.is_set():
            try:
                chunk = sock.recv(4096)
            except OSError:
                return
            if not chunk:
                return
            buffer += chunk
            while b"\n" in buffer:
                line, buffer = buffer.split(b"\n", 1)
                if not line.strip():
                    continue
                try:
                    message = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if self.on_message:
                    self.on_message(message)
