"""Static hand poses (fist, open palm, thumbs, pointing) from finger states.

MediaPipe Hands gives 21 3D points per hand. For each finger we measure
whether it is extended or curled, and a pose is a pattern of fingers:
thumb up = only the thumb out, point = only the index out, and so on. The
measurements compare distances within the hand, so they work at any angle,
any distance and for either hand. The direction of a thumb or a pointing
finger (up / down / left / right) is read from that finger itself.

  classify_hand()     - which pose the hand is showing in this frame
  StaticPoseDetector  - fires a pose once it has been held still long enough,
                        ignoring short glitches; direction poses repeat while held
"""
import math
from dataclasses import dataclass

# Names sent over the socket in hand mode (see gestures.md).
HAND_GESTURES = [
    "open_palm",
    "fist",
    "thumb_up",
    "thumb_down",
    "thumb_left",
    "thumb_right",
    "point_up",
    "point_down",
]
MODE_SWITCH = "love_you"    # 🤟 held = switch between hand mode and Maestro mode
# Direction poses repeat while held, like an arrow key, so moving the
# highlight twice needs no other pose in between.
REPEATING = {"thumb_left", "thumb_right", "point_up", "point_down"}
ALL_POSES = HAND_GESTURES + [MODE_SWITCH]

WRIST, THUMB_MCP, THUMB_TIP = 0, 2, 4
INDEX_MCP, INDEX_TIP, MIDDLE_MCP = 5, 8, 9
FINGER_JOINTS = [(6, 8), (10, 12), (14, 16), (18, 20)]   # (middle joint, tip): index .. pinky
THUMB_REST = (6, 7, 10, 11)     # where the thumb tip lies in a fist
FINGER_NAMES = "TIMRP"          # thumb, index, middle, ring, pinky
_NOTHING = object()             # "no pending reading" (None means "no hand")


@dataclass
class HandConfig:
    # A finger is extended when its tip is this much farther from the wrist
    # than its middle joint (a curled finger folds back towards the palm).
    finger_extended: float = 1.10
    # The thumb is extended when its tip is at least this far (in palm
    # lengths) from where it rests in a fist: on the index / middle fingers.
    thumb_extended: float = 0.55
    # A thumb / pointing finger shorter than this on screen (in palm lengths)
    # is pointing at the camera, so its direction cannot be read.
    min_direction_length: float = 0.35


def hand_size(hand):
    """Palm length: wrist to middle knuckle."""
    return math.dist(hand[WRIST], hand[MIDDLE_MCP]) or 1.0


def finger_states(hand, cfg=None):
    """[thumb, index, middle, ring, pinky]: True = extended, False = curled."""
    cfg = cfg or HandConfig()
    wrist = hand[WRIST]
    thumb_gap = min(math.dist(hand[THUMB_TIP], hand[j]) for j in THUMB_REST) / hand_size(hand)
    states = [thumb_gap > cfg.thumb_extended]
    for pip, tip in FINGER_JOINTS:
        states.append(math.dist(wrist, hand[tip]) > cfg.finger_extended * math.dist(wrist, hand[pip]))
    return states


def _direction(hand, base, tip, cfg):
    """up / down / left / right of the base -> tip line on screen, or None if too short."""
    dx = hand[tip][0] - hand[base][0]
    dy = hand[tip][1] - hand[base][1]       # screen y grows downwards
    if math.hypot(dx, dy) < cfg.min_direction_length * hand_size(hand):
        return None
    if abs(dx) > abs(dy):
        return "right" if dx > 0 else "left"
    return "down" if dy > 0 else "up"


def classify_hand(hand, cfg=None):
    """hand = 21 (x, y, z) points in display coordinates. Returns a pose name or None."""
    cfg = cfg or HandConfig()
    thumb, index, middle, ring, pinky = finger_states(hand, cfg)
    if index and middle and ring and pinky:
        return "open_palm"
    if index and pinky and not (middle or ring):
        return MODE_SWITCH                  # thumb optional: 🤟 and 🤘 both work
    if index and not (middle or ring or pinky):
        d = _direction(hand, INDEX_MCP, INDEX_TIP, cfg)
        return f"point_{d}" if d in ("up", "down") else None
    if not (index or middle or ring or pinky):
        if not thumb:
            return "fist"
        d = _direction(hand, THUMB_MCP, THUMB_TIP, cfg)
        return f"thumb_{d}" if d else None
    return None


@dataclass
class PoseConfig:
    hold: float = 0.5           # seconds a pose must be held before it fires
    switch_hold: float = 1.5    # longer for the mode switch, so it is never accidental
    fist_hold: float = 1.0      # longer for Back: a hand closing between poses passes through a fist
    grace: float = 0.25         # misreads / lost frames shorter than this are ignored
    release: float = 0.3        # a pose must be gone this long before it can fire again
    cooldown: float = 0.8       # minimum gap between any two fired poses
    repeat_every: float = 0.8   # a held direction pose (REPEATING) fires again this often
    max_speed: float = 2.0      # palm lengths / s; a moving hand is not holding a pose
    speed_smoothing: float = 0.5


class StaticPoseDetector:
    """Fires a pose once when it has been held. Holding longer repeats only the
    direction poses (REPEATING), every `repeat_every` seconds, like an arrow key.

    A different reading (or no hand) must last longer than `grace` before it
    replaces the pose being held, so a few bad frames do not restart the hold.
    """

    def __init__(self, config=None):
        self.cfg = config or PoseConfig()
        self.candidate = None
        self.progress = 0.0         # 0..1, for the hold ring on screen
        self._since = None
        self._other = _NOTHING      # a different reading that may replace the candidate
        self._other_since = None
        self._fired = None
        self._fired_seen = None
        self._last_fire = -math.inf
        self._prev = None
        self._speed = 0.0

    def hold_time(self, name):
        if name == MODE_SWITCH:
            return self.cfg.switch_hold
        return self.cfg.fist_hold if name == "fist" else self.cfg.hold

    def update(self, t, name, wrist=None, size=None):
        """name = pose read this frame (None = no hand / no pose). Returns a pose name when it fires."""
        if wrist is not None and size and self._prev is not None and t > self._prev[0]:
            raw = math.dist(wrist[:2], self._prev[1][:2]) / (t - self._prev[0]) / size
            a = self.cfg.speed_smoothing
            self._speed = a * raw + (1 - a) * self._speed
        self._prev = (t, wrist) if wrist is not None else None

        # Let the fired pose fire again only after it has really been let go.
        if self._fired is not None:
            if name == self._fired:
                self._fired_seen = t
            elif t - self._fired_seen > self.cfg.release:
                self._fired = None

        if name == self.candidate:
            self._other = _NOTHING
        else:
            if name != self._other:
                self._other, self._other_since = name, t
            if self.candidate is None or t - self._other_since >= self.cfg.grace:
                self.candidate, self._since, self._other = name, self._other_since, _NOTHING
        if self._speed > self.cfg.max_speed:
            self._since = t

        if self.candidate is None:
            self.progress = 0.0
            return None
        if self.candidate == self._fired:
            if self.candidate not in REPEATING or name != self.candidate or self._speed > self.cfg.max_speed:
                self.progress = 0.0
                return None
            since_last = t - self._last_fire
            self.progress = min(1.0, since_last / self.cfg.repeat_every)
            if since_last >= self.cfg.repeat_every:
                self._fired_seen = self._last_fire = t
                self.progress = 0.0
                return self.candidate
            return None
        held = t - self._since
        self.progress = min(1.0, held / self.hold_time(self.candidate))
        # Fire only on a frame that actually shows the pose, never during a glitch.
        if held >= self.hold_time(self.candidate) and name == self.candidate \
                and t - self._last_fire >= self.cfg.cooldown:
            self._fired, self._fired_seen, self._last_fire = self.candidate, t, t
            self.progress = 0.0
            return self.candidate
        return None
