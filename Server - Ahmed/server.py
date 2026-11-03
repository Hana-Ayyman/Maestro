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
  * If the context module (Marwan) is not connected yet, a fallback maps each
    gesture to a load_content using the default table from gestures.md, so the
    whole chain can be tested before his part is done. Disable: --no-fallback.

Run:  python server.py [--host 127.0.0.1] [--port 65434] [--no-fallback] [-v]
"""
import argparse
import asyncio
import json
import logging
import time

LOG = logging.getLogger("maestro")

MODULES = {"gesture", "bluetooth", "context", "ui"}

# type -> (sources allowed to send it, modules that receive it)
ROUTES = {
    "gesture_detected": ({"gesture"}, ["context"]),
    "mode_changed": ({"gesture"}, ["context", "ui"]),
    "presence_changed": ({"gesture"}, ["context", "ui"]),
    "user_discovered": ({"bluetooth"}, ["context", "ui"]),
    "user_lost": ({"bluetooth"}, ["context", "ui"]),
    "load_content": ({"context", "server"}, ["ui"]),
    "set_mode": ({"ui", "context"}, ["gesture"]),
    "ui_state": ({"ui"}, ["context"]),
}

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
}

# Default gesture -> action table (gestures.md). Only used by the fallback.
DEFAULT_ACTIONS = {
    "open_palm": "play_pause", "fist": "back", "thumb_up": "like", "thumb_down": "unlike",
    "thumb_right": "next_track", "thumb_left": "previous_track",
    "point_up": "volume_up", "point_down": "volume_down",
    "swipe_right": "next_track", "swipe_left": "previous_track",
    "swipe_up": "volume_up", "swipe_down": "volume_down",
    "circle": "play_pause", "check": "like", "z": "back",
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
    def __init__(self, fallback=True):
        self.fallback = fallback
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
        elif kind in ("mode_changed", "presence_changed"):
            self.cache[kind] = msg
        elif kind == "gesture_detected":
            msg = {**msg, "data": {**data, "user_id": self.current_user}}

        LOG.info("%-9s %-17s %s", msg["source"], kind, msg["data"])
        delivered = [self.send(t, msg) for t in targets]

        if kind == "gesture_detected" and self.fallback and "context" not in self.clients:
            self.fallback_context(msg)
        elif not any(delivered):
            LOG.info("  (nobody online to receive %s)", kind)

    def send(self, module, msg):
        writer = self.clients.get(module)
        if writer is None or writer.is_closing():
            return False
        writer.write(encode(msg))
        return True

    def fallback_context(self, gesture_msg):
        """Stand-in for Marwan's context logic until his module connects."""
        data = gesture_msg["data"]
        out = {"type": "load_content", "source": "server", "ts": time.time(), "data": {
            "screen": "now_playing",
            "user_id": data.get("user_id"),
            "action": DEFAULT_ACTIONS.get(data["gesture"], "none"),
            "content": {},
            "trigger": {"kind": "gesture", "value": data["gesture"]},
        }}
        LOG.info("%-9s %-17s %s  [fallback]", "server", "load_content", out["data"])
        self.send("ui", out)


async def start(host="127.0.0.1", port=65434, fallback=True):
    server = MaestroServer(fallback)
    return server, await asyncio.start_server(server.handle, host, port)


async def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=65434)
    p.add_argument("--no-fallback", action="store_true", help="do not answer gestures when the context module is offline")
    p.add_argument("-v", "--verbose", action="store_true")
    args = p.parse_args()
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(asctime)s  %(message)s", datefmt="%H:%M:%S")
    _, tcp = await start(args.host, args.port, not args.no_fallback)
    LOG.info("Maestro server listening on %s:%d  (Ctrl+C to stop)", args.host, args.port)
    async with tcp:
        await tcp.serve_forever()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
