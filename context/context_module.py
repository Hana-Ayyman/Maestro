"""
Maestro context module (Marwan): "Load different content based on context".

Implements docs/context-rules.md (agreement #3, rules R1-R9 and the gestures-by-screen
table in section 2.5). It connects to the socket server, reads messages from the
gesture module, the Bluetooth module and the UI (ui_state), and sends `load_content`.

Phase IV adds rules R10-R16 (face, objects, emotion, object gestures, age), the context
theme sent with every load_content (theme.py), and context-driven CRUD through the
backend (backend_client.py): docs/context-rules.md §8.

Run:
    python context_module.py                       # 127.0.0.1:65434, backend 127.0.0.1:8000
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

from theme import band_of, theme_for

SOURCE = "context"

# --------------------------------------------------------------------------- #
# TIMINGS (context-rules R2-R7, Phase 1 section 1.6-1.7)                      #
# --------------------------------------------------------------------------- #
AWAY_DIM_S = 10.0         # R7a: nobody in view this long -> dim the UI
AWAY_PAUSE_S = 60.0       # R7b: still nobody -> pause the music
UNDO_WINDOW_S = 3.0       # R2/R4: fist within 3 s cancels a sign-in / switch
NEWCOMER_S = 5.0          # R3: "X is nearby, thumbs up to switch" stays this long
FIRST_VISIT_HELP = True   # open Help the first time a user signs in (per run)

# Phase IV (context-rules §8.2); same values as ui/src/config/context.ts PHASE4_TIMING
EMOTION_MIN_INTERVAL_S = 10.0   # R13: the emotion tint changes at most this often
HAPPY_CREATE_S = 5.0            # R13-C: happy this long while a song plays -> Happy Moments
FROWN_SKIP_S = 10.0             # R13-D: a skip this soon after an angry face removes the song
PHONE_PAUSE_S = 2.0             # R12: a phone in view this long pauses the music
GUEST_WIPE_S = 20.0             # R11b: no guest face this long -> delete the guest's data

OBJECT_PLAYLIST = {"cup": "Study Focus", "bottle": "Workout"}                      # R12
EMOTION_SUGGESTION = {"happy": "Happy Moments", "sad": "Comfort", "angry": "Calm", "disgust": "Calm"}  # R13
TIME_MIX = {"morning": ("Morning Mix", "focus"), "afternoon": ("Afternoon Mix", "energetic"),
            "evening": ("Evening Mix", "calm"), "night": ("Night Mix", "dark")}          # R8-U
MIX_NAMES = {"Daily Mix 1"} | {name for name, _ in TIME_MIX.values()}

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
    def __init__(self, clock=None, backend=None):
        self.clock = clock or time.time
        self.backend = backend      # context/backend_client.py, or None (no CRUD, neutral accent)
        # Phase IV context (context-rules §8)
        self.profile = {}           # active user's {"gender", "ageBand"}
        self.guest_profile = {}     # estimated by the face module for an unknown face
        self.emotion = None         # shown emotion (rate-limited, R13)
        self.emotion_shown_at = None
        self.pending_emotion = None
        self.happy_since = None
        self.happy_done = set()     # (user, song) already added to Happy Moments
        self.last_angry_at = None
        self.object_label = None    # cup / bottle in view (R12)
        self.phone_since = None
        self.phone_paused = False
        self.face_user = None
        self.guest_face_lost_at = None
        self.track = None           # ui_state.track: {id, title, artist, playlist_id, playing}
        self.band = None            # current R8 time band, for R8-U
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
    def _theme(self, now):
        prof = self.guest_profile if self.active_user in (None, "guest") else self.profile
        return theme_for(datetime.fromtimestamp(now).hour, prof.get("gender"), self.emotion,
                         self.object_label, prof.get("ageBand"))

    def _msg(self, now, screen, action="none", content=None, trigger=None, user_id="__active__"):
        if user_id == "__active__":
            user_id = self.active_user
        content = {**(content or {}), "theme": self._theme(now).as_dict()}      # context-rules §8.3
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
        self.profile = self._profile(uid)
        self.newcomer = None
        self.last_switch = {"prev": prev, "at": now}
        self.screen = "home"
        return self._msg(now, "home", content=content, user_id=uid,
                         trigger={"kind": "user", "value": uid})

    def _profile(self, uid):
        if uid in (None, "guest") or self.backend is None:
            return {}
        try:
            user = self.backend.get_user(uid) or {}
        except Exception as e:                       # backend down: neutral theme, keep going
            print(f"backend: {e}")
            return {}
        return {"gender": user.get("gender"), "ageBand": user.get("ageBand")}

    def _crud(self, what, fn, *args):
        """Context-driven CRUD; a backend error skips the step instead of breaking the rule."""
        if self.backend is None:
            return None
        try:
            result = fn(*args)
        except Exception as e:
            print(f"backend: {what} skipped ({e})")
            return None
        return True if result is None else result      # None means "failed" to callers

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
            # Phase IV camera messages (context-rules §8)
            "face_identified": self._face,
            "face_lost": self._face_lost,
            "object_detected": self._object,
            "object_lost": self._object_lost,
            "object_gesture": self._object_gesture,
            "emotion_changed": self._emotion,
        }.get(msg.get("type"))
        if self.band is None:
            self.band = band_of(datetime.fromtimestamp(now).hour)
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
        out += self._tick_phase4(now)
        return out

    def _tick_phase4(self, now):
        out = []
        # R13: an emotion held back by the 10 s limit is shown now.
        if self.pending_emotion and now - (self.emotion_shown_at or 0) >= EMOTION_MIN_INTERVAL_S:
            out += self._show_emotion(self.pending_emotion, now)
        # R13-C (Create): happy for 5 s while a song plays.
        if self.happy_since is not None and now - self.happy_since >= HAPPY_CREATE_S:
            out += self._happy_moment(now)
        # R12: a phone in view for 2 s pauses (Phase 1's phone-call rule).
        if self.phone_since is not None and not self.phone_paused and now - self.phone_since >= PHONE_PAUSE_S:
            self.phone_paused = True
            if self.active_user:
                out.append(self._here(now, action="pause", content={"message": "Phone call? Paused"},
                                      trigger={"kind": "object", "value": "cell phone"}))
        # R11b (Delete): the guest has been gone 20 s.
        if self.guest_face_lost_at is not None and now - self.guest_face_lost_at >= GUEST_WIPE_S:
            self.guest_face_lost_at = None
            if self.active_user == "guest":
                out.append(self._guest_left(now))
        # R8-U (Update): the time band changed.
        band = band_of(datetime.fromtimestamp(now).hour)
        if self.band is None:
            self.band = band
        elif band != self.band:
            self.band = band
            out.append(self._time_mix(now, band))
        return out

    def _happy_moment(self, now):
        self.happy_since = None
        uid, track = self.active_user, self.track or {}
        if not uid or uid == "guest" or not track.get("playing") or not track.get("id"):
            return []
        key = (uid, track["id"])
        if key in self.happy_done:
            return []
        self.happy_done.add(key)
        lists = self._crud("read playlists", self.backend.playlists_of, uid) if self.backend else None
        if lists is None:
            return []
        hm = next((p for p in lists if p["name"] == "Happy Moments"), None)
        if hm is None:
            hm = self._crud("create Happy Moments", self.backend.create_playlist, uid, "Happy Moments")
        if hm is None or self._crud("add song", self.backend.add_song, uid, hm["id"], track["id"]) is None:
            return []
        return [self._here(now, content={
            "refresh": True,
            "toast": {"emoji": "😊", "text": "You seem to enjoy this. Added to Happy Moments",
                      "undo": {"op": "remove_song", "playlist_id": hm["id"], "song_id": track["id"]}},
        }, trigger={"kind": "emotion", "value": "happy"})]

    def _time_mix(self, now, band):
        name, mood = TIME_MIX[band]
        trigger = {"kind": "time", "value": band}
        uid = self.active_user
        if not uid or uid == "guest" or self.backend is None:
            return self._here(now, trigger=trigger)            # the theme still changes
        lists = self._crud("read playlists", self.backend.playlists_of, uid) or []
        mix = next((p for p in lists if p["name"] in MIX_NAMES), None)
        songs = self._crud("songs by mood", self.backend.songs_by_mood, mood)
        if mix is None or songs is None or self._crud(
                "refill mix", self.backend.update_playlist, uid, mix["id"], name, songs) is None:
            return self._here(now, trigger=trigger)
        return self._here(now, content={"refresh": True, "message": f"{name} is ready"}, trigger=trigger)

    def _guest_left(self, now):
        self._crud("wipe guest", self.backend.wipe_guest) if self.backend else None
        self.active_user = None
        self.screen = "users"
        self.guest_profile = {}
        return self._msg(now, "users", action="pause", user_id=None,
                         content={"refresh": True, "message": "Guest left. Their session data was deleted."},
                         trigger={"kind": "face", "value": "unknown"})

    # -- Phase IV handlers (context-rules §8.2) -------------------------------
    def _face(self, data, now):
        uid = data.get("user_id")
        if not uid:
            return []
        known = uid != "unknown"
        if not known:
            self.guest_profile = {"gender": data.get("gender"), "ageBand": data.get("age_band")}
        self.face_user = uid
        if self.active_user == "guest" and not known:
            self.guest_face_lost_at = None
        who = uid if known else "guest"
        trigger = {"kind": "face", "value": who}
        if self.active_user is None:                                   # R10 / R11
            msg = self._sign_in(now, who, f"Face recognised: {who}" if known else "Welcome, guest", None)
            msg["data"]["trigger"] = trigger
            return [msg]
        if who == self.active_user:                                    # R10b
            return [self._here(now, content={"identity": {"user_id": who, "face": True,
                                                          "phone": who in self.nearby}}, trigger=trigger)]
        if known and not (self.newcomer and self.newcomer["id"] == who):   # someone else: like R3
            self.newcomer = {"id": who, "until": now + NEWCOMER_S}
            return [self._here(now, content={"newcomer": who}, trigger=trigger)]
        return []

    def _face_lost(self, data, now):
        if data.get("user_id") == self.face_user:
            self.face_user = None
        if data.get("user_id") == "unknown" and self.active_user == "guest":
            self.guest_face_lost_at = now
        return []

    def _object(self, data, now):
        label = data.get("label")
        trigger = {"kind": "object", "value": label}
        if label == "cell phone":
            if self.phone_since is None:
                self.phone_since = now
            return []
        if label not in OBJECT_PLAYLIST or not self.active_user:
            return []
        self.object_label = label
        playlist = OBJECT_PLAYLIST[label]
        self.screen = "playlist"
        icon = {"cup": "☕", "bottle": "🥤"}[label]
        return [self._msg(now, "playlist", content={"playlist": playlist, "message": f"{icon} {label.title()} seen: {playlist}"},
                          trigger=trigger)]

    def _object_lost(self, data, now):
        label = data.get("label")
        if label == "cell phone":
            self.phone_since, self.phone_paused = None, False
            return []
        if label != self.object_label:
            return []
        self.object_label = None
        return [self._here(now, content={"object": None}, trigger={"kind": "object", "value": f"{label} gone"})]

    def _object_gesture(self, data, now):                               # R16
        intent = INTENT.get(data.get("gesture"))
        if intent is None or not self.active_user:
            return []
        action = action_for(self.screen, intent)
        if action == "play_pause" and self.paused_by_away:
            action, self.paused_by_away = "resume", False
        return [self._here(now, action=action,
                           trigger={"kind": "object", "value": f"{data.get('label')}:{data.get('gesture')}"})]

    def _emotion(self, data, now):                                      # R13
        e = data.get("emotion")
        if not e:
            return []
        if e in ("angry", "disgust"):
            self.last_angry_at = now
        self.happy_since = (self.happy_since if self.emotion == "happy" and self.happy_since else now) if e == "happy" else None
        if self.emotion_shown_at is not None and now - self.emotion_shown_at < EMOTION_MIN_INTERVAL_S:
            self.pending_emotion = e
            return []
        return self._show_emotion(e, now)

    def _show_emotion(self, e, now):
        self.pending_emotion = None
        self.emotion, self.emotion_shown_at = e, now
        content = {"emotion": e}
        if e in EMOTION_SUGGESTION:
            content["suggested"] = EMOTION_SUGGESTION[e]
        return [self._here(now, content=content, trigger={"kind": "emotion", "value": e})]

    # -- handlers -----------------------------------------------------------
    def _ui_state(self, data, now):
        self.screen = data.get("screen") or self.screen
        self.playing = bool(data.get("playing"))
        self.undo_open = bool(data.get("undo_open"))
        if "track" in data:
            self.track = data.get("track")
        uid = data.get("user_id")
        if uid and uid != self.active_user:
            self.active_user = uid      # the user picked a profile (or Guest) in the UI
            self.profile = self._profile(uid)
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
        content = self._frown_skip(now) if action == "next_track" else {}
        if content.get("confirm"):
            trigger = {"kind": "emotion", "value": "angry"}
        return [self._here(now, action=action, trigger=trigger, content=content)]

    def _frown_skip(self, now):
        """R13-D (Delete): skipping a song within 10 s of an angry face offers to remove it from
        its playlist. The user confirms with a thumbs up (heuristic evaluation fix, H5 error
        prevention: a deletion inferred from a facial expression is never silent)."""
        track, uid = self.track or {}, self.active_user
        if (self.last_angry_at is None or now - self.last_angry_at > FROWN_SKIP_S or not uid or uid == "guest"
                or not track.get("id") or not track.get("playlist_id") or self.backend is None):
            return {}
        self.last_angry_at = None
        return {"confirm": {"op": "remove_song", "playlist_id": track["playlist_id"], "song_id": track["id"],
                            "text": f"Remove \"{track.get('title', 'this song')}\" from the playlist?"}}


# --------------------------------------------------------------------------- #
# SOCKET CLIENT                                                               #
# --------------------------------------------------------------------------- #
def _send(sock, msg):
    sock.sendall((json.dumps(msg) + "\n").encode("utf-8"))
    print("->", msg["type"], json.dumps(msg["data"]))


def run(host, port, backend_url=None):
    backend = None
    if backend_url:
        from backend_client import BackendClient
        backend = BackendClient(backend_url)
        print(f"context CRUD through {backend_url}")
    engine = ContextEngine(backend=backend)
    while True:
        try:
            with socket.create_connection((host, port), timeout=5) as sock:
                print(f"connected to {host}:{port}")
                sock.settimeout(1.0)
                _send(sock, {"type": "hello", "source": SOURCE, "ts": time.time(),
                             "data": {"module": "context", "version": 2}})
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
    ap.add_argument("--backend", default="http://127.0.0.1:8000",
                    help="backend for context-driven CRUD (Phase IV); 'none' to run without it")
    args = ap.parse_args()
    run(args.host, args.port, None if args.backend == "none" else args.backend)
