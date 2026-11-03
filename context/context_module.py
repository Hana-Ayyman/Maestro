"""
Maestro context module (Marwan): "Load different content based on context".

Implements docs/context-rules.md (agreement #3, rules R1-R9 and the gestures-by-screen
table in section 2.5). It connects to the socket server, reads messages from the
gesture module, the Bluetooth module and the UI (ui_state), and sends `load_content`.

Run:
    python context_module.py                       # 127.0.0.1:65434
    python context_module.py --host 192.168.1.5 --port 65434

Protocol: TCP, one JSON object per line, UTF-8. Every message: {type, source, ts, data}.

To change behaviour, edit the TABLES and TIMINGS below. The ContextEngine is pure
Python (no sockets), so test_context.py runs it offline.
"""
import argparse
import json
import socket
import time
from datetime import datetime

SOURCE = "context"

# --------------------------------------------------------------------------- #
# TIMINGS (context-rules R2-R7, Phase 1 section 1.6-1.7)                      #
# --------------------------------------------------------------------------- #
AWAY_DIM_S = 10.0         # R7a: nobody in view this long -> dim the UI
AWAY_PAUSE_S = 60.0       # R7b: still nobody -> pause the music
UNDO_WINDOW_S = 3.0       # R2/R4: fist within 3 s cancels a sign-in / switch
NEWCOMER_S = 5.0          # R3: "X is nearby, thumbs up to switch" stays this long
FIRST_VISIT_HELP = True   # open Help the first time a user signs in (per run)

# --------------------------------------------------------------------------- #
# TABLES                                                                      #
# --------------------------------------------------------------------------- #
# gesture name -> meaning (hand mode / Maestro mode pairs, context-rules 2.5)
INTENT = {
    "open_palm": "play_pause", "circle": "play_pause",
    "thumb_right": "right", "swipe_right": "right",
    "thumb_left": "left", "swipe_left": "left",
    "point_up": "up", "swipe_up": "up",
    "point_down": "down", "swipe_down": "down",
    "thumb_up": "yes", "check": "yes",
    "thumb_down": "unlike",
    "fist": "back", "z": "back",
}

# meaning -> action. Now Playing uses the player meaning; every other screen moves
# the highlight (the UI resolves focus_* and select itself).
ACTIONS = {
    "now_playing": {
        "play_pause": "play_pause", "right": "next_track", "left": "previous_track",
        "up": "volume_up", "down": "volume_down",
        "yes": "like", "unlike": "unlike", "back": "back",
    },
    "browse": {
        "play_pause": "play_pause", "right": "focus_right", "left": "focus_left",
        "up": "focus_up", "down": "focus_down",
        "yes": "select", "unlike": "unlike", "back": "back",
    },
}

# R8: (from_hour, to_hour, greeting, suggested playlist). Night wraps past midnight.
TIME_OF_DAY = [
    (5, 12, "Good morning", "Study Focus"),
    (12, 18, "Good afternoon", "Workout"),
    (18, 23, "Good evening", "Chill"),
    (23, 29, "Good night", "Late Night"),
]


def time_of_day(dt=None):
    dt = dt or datetime.now()
    h = dt.hour + 24 if dt.hour < 5 else dt.hour
    for lo, hi, greeting, playlist in TIME_OF_DAY:
        if lo <= h < hi:
            return greeting, playlist
    return TIME_OF_DAY[2][2], TIME_OF_DAY[2][3]


def action_for(screen, intent):
    table = ACTIONS["now_playing" if screen == "now_playing" else "browse"]
    return table.get(intent)


# --------------------------------------------------------------------------- #
# ENGINE (pure logic)                                                         #
# --------------------------------------------------------------------------- #
class ContextEngine:
    def __init__(self, clock=None):
        self.clock = clock or time.time
        self.nearby = {}            # user_id -> rssi (or None) for phones in range
        self.active_user = None
        self.screen = "users"       # reported by the UI in ui_state
        self.playing = False
        self.undo_open = False
        self.mode = "hand"
        self.present = True
        self.absent_since = None
        self.dimmed = False
        self.paused_by_away = False
        self.newcomer = None        # {"id", "until"}
        self.last_switch = None     # {"prev", "at"}
        self.visited = set()

    # -- helpers ------------------------------------------------------------
    def _msg(self, now, screen, action="none", content=None, trigger=None, user_id="__active__"):
        if user_id == "__active__":
            user_id = self.active_user
        return {
            "type": "load_content", "source": SOURCE, "ts": now,
            "data": {"screen": screen, "user_id": user_id, "action": action,
                     "content": content or {}, "trigger": trigger or {}},
        }

    def _here(self, now, **kw):
        return self._msg(now, self.screen, **kw)

    def _sign_in(self, now, uid, message, prev):
        """R2 / R4 / R5: Home for this user with R8's greeting and playlist."""
        greeting, playlist = time_of_day(datetime.fromtimestamp(now))
        content = {"greeting": greeting, "suggested": playlist, "message": message}
        if FIRST_VISIT_HELP and uid not in self.visited:
            content["first_visit"] = True
        self.visited.add(uid)
        self.active_user = uid
        self.newcomer = None
        self.last_switch = {"prev": prev, "at": now}
        self.screen = "home"
        return self._msg(now, "home", content=content, user_id=uid,
                         trigger={"kind": "user", "value": uid})

    def _name(self, uid):
        return uid  # the UI shows real names; ids are enough for toasts here

    def _best_nearby(self, exclude=None):
        others = [(u, r) for u, r in self.nearby.items() if u != exclude]
        if not others:
            return None
        others.sort(key=lambda p: p[1] if p[1] is not None else -999, reverse=True)
        return others[0][0]

    # -- main entry ---------------------------------------------------------
    def handle(self, msg, now=None):
        now = self.clock() if now is None else now
        data = msg.get("data") or {}
        handler = {
            "user_discovered": self._user_discovered,
            "user_lost": self._user_lost,
            "gesture_detected": self._gesture,
            "presence_changed": self._presence,
            "ui_state": self._ui_state,
            "mode_changed": self._mode,
        }.get(msg.get("type"))
        return handler(data, now) if handler else []   # hello, set_mode, load_content: not ours

    def tick(self, now=None):
        """Call about once a second: R3 prompt expiry, R7a dim, R7b pause."""
        now = self.clock() if now is None else now
        out = []
        if self.newcomer and now >= self.newcomer["until"]:
            self.newcomer = None
            out.append(self._here(now, content={"newcomer": None}))
        if not self.present and self.absent_since is not None:
            gone = now - self.absent_since
            if gone >= AWAY_DIM_S and not self.dimmed:
                self.dimmed = True
                out.append(self._here(now, content={"overlay": "away"},
                                      trigger={"kind": "presence", "value": "absent"}))
            if gone >= AWAY_PAUSE_S and not self.paused_by_away:
                self.paused_by_away = True
                out.append(self._here(now, action="pause", content={"overlay": "away"},
                                      trigger={"kind": "presence", "value": "absent"}))
        return out

    # -- handlers -----------------------------------------------------------
    def _ui_state(self, data, now):
        self.screen = data.get("screen") or self.screen
        self.playing = bool(data.get("playing"))
        self.undo_open = bool(data.get("undo_open"))
        uid = data.get("user_id")
        if uid and uid != self.active_user:
            self.active_user = uid      # the user picked a profile (or Guest) in the UI
            self.newcomer = None
        return []

    def _mode(self, data, now):
        self.mode = data.get("mode", self.mode)      # R9: never changes the screen
        return []

    def _user_discovered(self, data, now):
        uid = data.get("user_id")
        if not uid:
            return []
        self.nearby[uid] = data.get("rssi")
        if self.active_user is None:                                   # R2
            return [self._sign_in(now, uid, f"Phone found: {self._name(uid)}", None)]
        if uid == self.active_user:
            return []
        if self.newcomer and self.newcomer["id"] == uid:               # refresh, no re-prompt
            return []
        self.newcomer = {"id": uid, "until": now + NEWCOMER_S}         # R3
        return [self._here(now, content={"newcomer": uid},
                           trigger={"kind": "user", "value": uid})]

    def _user_lost(self, data, now):
        uid = data.get("user_id")
        self.nearby.pop(uid, None)
        out = []
        if self.newcomer and self.newcomer["id"] == uid:
            self.newcomer = None
            out.append(self._here(now, content={"newcomer": None}))
        if uid != self.active_user:
            return out
        nxt = self._best_nearby(exclude=uid)                            # R5
        if nxt:
            return [self._sign_in(now, nxt, f"{self._name(uid)} left. Switched to {self._name(nxt)}", uid)]
        self.active_user = None
        self.screen = "users"
        return [self._msg(now, "users", action="pause", user_id=None,
                          content={"message": f"Paused. {self._name(uid)}'s phone left."},
                          trigger={"kind": "user", "value": uid})]

    def _presence(self, data, now):
        present = bool(data.get("present"))
        if present == self.present:
            return []
        self.present = present
        if not present:
            self.absent_since = now
            return []
        self.absent_since = None                                        # R7c
        was_dimmed = self.dimmed
        self.dimmed = False
        if was_dimmed:
            return [self._here(now, content={"overlay": None},
                               trigger={"kind": "presence", "value": "present"})]
        return []

    def _gesture(self, data, now):
        gesture = data.get("gesture")
        intent = INTENT.get(gesture)
        if intent is None:
            return []                                                   # unmapped: ignore
        trigger = {"kind": "gesture", "value": gesture}

        # Fist right after a sign-in / switch cancels it (R2, R4).
        if intent == "back" and self.last_switch and now - self.last_switch["at"] < UNDO_WINDOW_S:
            prev = self.last_switch["prev"]
            self.last_switch = None
            if prev:
                return [self._sign_in(now, prev, f"Back to {self._name(prev)}", None)]
            self.active_user = None
            self.screen = "users"
            return [self._msg(now, "users", user_id=None, trigger=trigger,
                              content={"message": "Sign-in cancelled"})]

        # Thumbs up while the "X is nearby" prompt shows confirms the switch (R4).
        if intent == "yes" and self.newcomer and now < self.newcomer["until"]:
            nid = self.newcomer["id"]
            return [self._sign_in(now, nid, f"Switched to {self._name(nid)}", self.active_user)]

        action = action_for(self.screen, intent)
        if action == "play_pause" and self.paused_by_away:              # R7c
            action = "resume"
            self.paused_by_away = False
        return [self._here(now, action=action, trigger=trigger)]


# --------------------------------------------------------------------------- #
# SOCKET CLIENT                                                               #
# --------------------------------------------------------------------------- #
def _send(sock, msg):
    sock.sendall((json.dumps(msg) + "\n").encode("utf-8"))
    print("->", msg["type"], json.dumps(msg["data"]))


def run(host, port):
    engine = ContextEngine()
    while True:
        try:
            with socket.create_connection((host, port), timeout=5) as sock:
                print(f"connected to {host}:{port}")
                sock.settimeout(1.0)
                _send(sock, {"type": "hello", "source": SOURCE, "ts": time.time(),
                             "data": {"module": "context", "version": 1}})
                buf = b""
                while True:
                    try:
                        chunk = sock.recv(4096)
                        if chunk == b"":
                            print("server closed the connection")
                            break
                        buf += chunk
                    except socket.timeout:
                        pass
                    while b"\n" in buf:
                        line, buf = buf.split(b"\n", 1)
                        if not line.strip():
                            continue
                        try:
                            msg = json.loads(line.decode("utf-8"))
                        except ValueError:
                            print("skipping bad line:", line[:80])
                            continue
                        print("<-", msg.get("type"), json.dumps(msg.get("data")))
                        for out in engine.handle(msg):
                            _send(sock, out)
                    for out in engine.tick():
                        _send(sock, out)
        except OSError as e:
            print(f"connection problem ({e}); retrying in 2 s")
        time.sleep(2)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Maestro context module")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=65434)
    args = ap.parse_args()
    run(args.host, args.port)
