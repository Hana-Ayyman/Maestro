"""Maestro socket server (Ahmed): connects the gesture, bluetooth, context and UI modules.

Transport : TCP, one JSON object per line (UTF-8), see message-format.json.
Default   : 127.0.0.1:65434   (use --host 0.0.0.0 if modules run on other laptops)

What it does
  * Each module connects and sends `hello` {module}. The server remembers who is who.
  * Every other message is validated and routed by its `type` (see ROUTES).
  * Gestures carry no user: the server adds `user_id` (the current Bluetooth user)
    to every gesture_detected before passing it to the context module.
  * Late joiners (e.g. the UI starting after the gesture module) get the last
    known mode / presence / users replayed, so nobody starts blind.
  * The context module decides what every gesture does. While it is offline,
    gestures are not answered; the web app's own copy of the rules
    (ui/src/input/mockContext.ts) covers the Dev Simulator.

Phase IV adds the camera features (objects, face, emotion, gaze, calibration), all
sent by the gesture module's process; see ROUTES. The latest face and emotion are
replayed to late joiners like mode and presence.

Run:  python server.py [--host 127.0.0.1] [--port 65434] [-v]
"""
import argparse
import asyncio
import json
import logging

LOG = logging.getLogger("maestro")

MODULES = {"gesture", "bluetooth", "context", "ui"}

# type -> (sources allowed to send it, modules that receive it)
ROUTES = {
    "gesture_detected": ({"gesture"}, ["context"]),
    "mode_changed": ({"gesture"}, ["context", "ui"]),
    "presence_changed": ({"gesture"}, ["context", "ui"]),
    "user_discovered": ({"bluetooth"}, ["context", "ui"]),
    "user_lost": ({"bluetooth"}, ["context", "ui"]),
    "load_content": ({"context"}, ["ui"]),
    "set_mode": ({"ui", "context"}, ["gesture"]),
    "ui_state": ({"ui"}, ["context", "gesture"]),   # gesture: the AR record shows the current song
    # Phase IV: camera features run inside the gesture module's process.
    "object_detected": ({"gesture"}, ["context", "ui"]),
    "object_lost": ({"gesture"}, ["context", "ui"]),
    "object_gesture": ({"gesture"}, ["context", "ui"]),
    "face_identified": ({"gesture"}, ["context", "ui"]),
    "face_lost": ({"gesture"}, ["context", "ui"]),
    "emotion_changed": ({"gesture"}, ["context", "ui"]),
    "gaze_point": ({"gesture"}, ["ui"]),             # ~15 Hz, feedback only (heatmap, gaze highlight)
    "calibration": ({"ui", "gesture"}, ["gesture", "ui"]),
    "enrollment": ({"ui", "gesture"}, ["gesture", "ui"]),   # face enrollment from the web app's Set up screen
}

# Phase IV: the latest of these is replayed to a module that connects late.
CACHED = ("mode_changed", "presence_changed", "face_identified", "emotion_changed")

# type -> required keys inside `data`
REQUIRED = {
    "hello": ["module"],
    "gesture_detected": ["gesture", "mode"],
    "mode_changed": ["mode"],
    "set_mode": ["mode"],
    "presence_changed": ["present"],
    "user_discovered": ["user_id", "device_address"],
    "user_lost": ["user_id"],
    "load_content": ["screen"],
    "ui_state": ["screen"],
    "object_detected": ["label", "track_id"],
    "object_lost": ["label", "track_id"],
    "object_gesture": ["label", "track_id", "gesture"],
    "face_identified": ["user_id"],
    "face_lost": ["user_id"],
    "emotion_changed": ["emotion"],
    "gaze_point": ["x", "y"],
    "calibration": ["phase"],
    "enrollment": ["phase"],
}

def validate(msg):
    """Return an error string, or None if the message is well formed."""
    if not isinstance(msg, dict):
        return "not a JSON object"
    for key in ("type", "source", "ts", "data"):
        if key not in msg:
            return f"missing '{key}'"
    if not isinstance(msg["data"], dict):
        return "'data' must be an object"
    kind = msg["type"]
    if kind != "hello" and kind not in ROUTES:
        return f"unknown type '{kind}'"
    for key in REQUIRED[kind]:
        if key not in msg["data"]:
            return f"{kind}: missing data.{key}"
    return None


def encode(msg):
    return (json.dumps(msg) + "\n").encode("utf-8")


class MaestroServer:
    def __init__(self):
        self.clients = {}       # module -> StreamWriter
        self.users = {}         # user_id -> last user_discovered message (insertion order = recency)
        self.cache = {}         # type -> last mode_changed / presence_changed message

    # ---- state ---------------------------------------------------------
    @property
    def current_user(self):
        """Most recently discovered user who has not been lost. None if nobody."""
        return next(reversed(self.users), None)

    # ---- connections ---------------------------------------------------
    async def handle(self, reader, writer):
        peer = writer.get_extra_info("peername")
        module = None
        LOG.info("connection from %s", peer)
        try:
            while True:
                try:
                    line = await reader.readline()
                except ValueError:              # line longer than the stream limit
                    LOG.warning("%s: line too long, dropped", peer)
                    continue
                if not line:
                    break
                line = line.strip()
                if not line:
                    continue
                try:
                    msg = json.loads(line)
                except json.JSONDecodeError:
                    LOG.warning("%s: bad JSON ignored: %r", peer, line[:80])
                    continue
                error = validate(msg)
                if error:
                    LOG.warning("%s: %s - ignored", peer, error)
                    continue
                if msg["type"] == "hello":
                    module = msg["data"]["module"]
                    if module not in MODULES:
                        LOG.warning("%s: unknown module '%s'", peer, module)
                        module = None
                        continue
                    self.register(module, writer)
                    continue
                if module is None and msg["source"] in MODULES:     # forgot hello: be lenient
                    module = msg["source"]
                    self.register(module, writer)
                self.route(msg)
        except ConnectionError:
            pass
        finally:
            if module and self.clients.get(module) is writer:
                del self.clients[module]
                LOG.info("%s disconnected", module)
            writer.close()

    def register(self, module, writer):
        old = self.clients.get(module)
        if old is not None and old is not writer:
            old.close()                          # a module reconnected: newest wins
        self.clients[module] = writer
        LOG.info("%s connected  (online: %s)", module, ", ".join(sorted(self.clients)))
        for msg in self.replay_for(module):
            self.send(module, msg)

    def replay_for(self, module):
        cached = list(self.cache.values()) + list(self.users.values())
        return [m for m in cached if module in ROUTES[m["type"]][1]]

    # ---- routing -------------------------------------------------------
    def route(self, msg):
        kind, data = msg["type"], msg["data"]
        allowed, targets = ROUTES[kind]
        if msg["source"] not in allowed:
            LOG.warning("%s may not send %s - dropped", msg["source"], kind)
            return

        if kind == "user_discovered":
            self.users.pop(data["user_id"], None)        # re-insert = most recent
            self.users[data["user_id"]] = msg
        elif kind == "user_lost":
            self.users.pop(data["user_id"], None)
        elif kind in CACHED:
            self.cache[kind] = msg
        elif kind == "face_lost":
            self.cache.pop("face_identified", None)
        elif kind == "gesture_detected":
            msg = {**msg, "data": {**data, "user_id": self.current_user}}

        if kind != "gaze_point":                       # 15 Hz would flood the log
            LOG.info("%-9s %-17s %s", msg["source"], kind, msg["data"])
        delivered = [self.send(t, msg) for t in targets if t != msg["source"]]

        if not any(delivered) and kind != "gaze_point":
            LOG.info("  (nobody online to receive %s)", kind)

    def send(self, module, msg):
        writer = self.clients.get(module)
        if writer is None or writer.is_closing():
            return False
        writer.write(encode(msg))
        return True


async def start(host="127.0.0.1", port=65434):
    server = MaestroServer()
    return server, await asyncio.start_server(server.handle, host, port)


async def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=65434)
    p.add_argument("-v", "--verbose", action="store_true")
    args = p.parse_args()
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(asctime)s  %(message)s", datefmt="%H:%M:%S")
    _, tcp = await start(args.host, args.port)
    LOG.info("Maestro server listening on %s:%d  (Ctrl+C to stop)", args.host, args.port)
    async with tcp:
        await tcp.serve_forever()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
