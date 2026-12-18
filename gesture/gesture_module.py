"""Maestro gesture module: MediaPipe -> gestures -> socket.

Two modes:
  hand mode (default) - static hand poses (MediaPipe Hands, finger states):
                        open palm, fist, thumbs, pointing. Hold a pose
                        still until its ring fills.
  Maestro mode        - draw in the air with your index fingertip
                        (MediaPipe Hands + the $1 recognizer; --recognizer dollarpy
                        for Phase II's DollarPy): hold still until
                        READY, then draw the gesture (swipe, circle, check,
                        Z). A swipe ends as soon as the finger heads back,
                        so you can swipe and return in one movement.
Hold the "love you" sign (thumb, index and pinky up) to switch modes.

The camera preview is streamed to the web app's tracking card
(http://127.0.0.1:8766/stream); --window also opens it here.

Phase IV: the same process runs the camera features in vision/pipeline.py on their own
thread (YOLO objects with $1 object gestures, face ID, emotion, gaze, the AR record).
Turn any off with --no-objects / --no-face / --no-emotion / --no-gaze / --no-ar.

Run:  python gesture_module.py              (connects to 127.0.0.1:65434)
      python gesture_module.py --no-socket  (camera + recognition only)
      python gesture_module.py --window     (also show the OpenCV window; keys m = mode, q = quit)
Stop with Ctrl+C.
"""
import argparse
import sys
import time
from pathlib import Path

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "shared"))   # shared/socket_client.py
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))              # vision/ (Phase IV camera features)
from gesture_recognizer import GestureClassifier, GestureSegmenter
from hand_poses import (FINGER_NAMES, INDEX_TIP, MODE_SWITCH, StaticPoseDetector, classify_hand, finger_states,
                        hand_size)
from skeleton_tracker import SkeletonTracker
from socket_client import MaestroClient
from video_stream import CameraReader, FrameStream, VirtualCam

from vision.pipeline import STAGE_NAMES, Pipeline

# Phase 1 colours (BGR): purple = gesture, green = OK, amber = warning, red = lost.
PURPLE = (255, 92, 124)
GREEN = (151, 220, 61)
AMBER = (32, 176, 255)
RED = (60, 60, 230)
GREY = (170, 170, 170)
STATE_STYLE = {
    "out": ("RAISE HAND", GREY),
    "arming": ("HOLD STILL", AMBER),
    "ready": ("READY", GREEN),
    "recording": ("RECORDING", PURPLE),
}
MODES = ("hand", "maestro")
ABSENT_AFTER = 2.0     # seconds without a skeleton before "nobody here"
FINGER_SCALE = 1.5     # Maestro-mode distances are measured in this many palm lengths
RESULT_SHOW_FOR = 1.5


def parse_args():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--camera", type=int, default=0)
    p.add_argument("--video", help="read this video file instead of the webcam (testing without a camera)")
    p.add_argument("--mode", choices=MODES, default="hand", help="mode to start in")
    p.add_argument("--hand", choices=["right", "left"], default="right", help="arm used in Maestro mode")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=65434)
    p.add_argument("--no-socket", action="store_true", help="run without connecting to the server")
    p.add_argument("--complexity", type=int, choices=[0, 1, 2], default=0,
                   help="Pose model size (2 = slowest). Pose only gives the gesture zone and presence, so 0 is enough")
    p.add_argument("--recognizer", choices=["one_dollar", "dollarpy"], default="one_dollar",
                   help="Maestro-mode classifier: the $1 recognizer (Phase IV, default) or DollarPy ($P)")
    p.add_argument("--min-score", type=float, default=None,
                   help="score needed to accept an air gesture (default 0.80 for $1, 0.40 for DollarPy)")
    p.add_argument("--templates", default=str(Path(__file__).resolve().parent / "recorded_templates"),
                   help="folder of recorded arm templates")
    p.add_argument("--no-builtin", action="store_true", help="use only recorded arm templates")
    p.add_argument("--window", action="store_true", help="also show the preview in an OpenCV window")
    p.add_argument("--stream-port", type=int, default=8766, help="port of the preview stream for the web app")
    p.add_argument("--no-virtual-cam", action="store_true",
                   help="do not feed the virtual camera (used by the Unity / Vuforia scene)")
    # Phase IV camera features (vision/pipeline.py), all on by default
    for name in STAGE_NAMES:
        p.add_argument(f"--no-{name}", action="store_true", help=f"turn off the Phase IV {name} stage")
    return p.parse_args()


class PacedVideo:
    """A video file read at its own frame rate, like a webcam (for --video)."""

    def __init__(self, path):
        self.cap = cv2.VideoCapture(path)
        self.gap = 1.0 / (self.cap.get(cv2.CAP_PROP_FPS) or 30.0)
        self.next_t = time.monotonic()

    def read(self):
        delay = self.next_t - time.monotonic()
        if delay > 0:
            time.sleep(delay)
        self.next_t = max(self.next_t + self.gap, time.monotonic() - self.gap)
        return self.cap.read()

    def set(self, *args):
        return self.cap.set(*args)

    def release(self):
        self.cap.release()


def put(frame, text, org, color, scale=0.6, thickness=2):
    cv2.putText(frame, text, org, cv2.FONT_HERSHEY_SIMPLEX, scale, (0, 0, 0), thickness + 3, cv2.LINE_AA)
    cv2.putText(frame, text, org, cv2.FONT_HERSHEY_SIMPLEX, scale, color, thickness, cv2.LINE_AA)


def pt(p):
    return int(p[0]), int(p[1])


def render(raw, snap, tracker, window):
    """Draw the latest tracking state onto a camera frame (in place) and mirror it.

    Runs on whichever frame is newest, so the preview moves at camera speed
    while MediaPipe works on its own frame; the skeleton is at most one
    processing step behind the image.
    """
    tracker.draw(raw, snap["results"])
    frame = cv2.flip(raw, 1)
    h, w = frame.shape[:2]
    hand, tip, mode = snap["hand"], snap["tip"], snap["mode"]
    if snap["zone_y"] is not None:
        cv2.line(frame, (0, snap["zone_y"]), (w, snap["zone_y"]), PURPLE, 1, cv2.LINE_AA)
    if hand:
        # Which fingers the module sees as extended (green) or curled (grey).
        for i, (letter, up) in enumerate(zip(FINGER_NAMES, snap["fingers"])):
            c = (w - 170 + i * 32, 30)
            cv2.circle(frame, c, 13, GREEN if up else GREY, -1 if up else 2, cv2.LINE_AA)
            put(frame, letter, (c[0] - 7, c[1] + 6), (255, 255, 255), 0.5, 1)
    if hand and snap["candidate"]:
        # Hold ring (Phase 1 dwell ring) around the palm.
        r = int(hand_size(hand) * 1.1)
        cv2.ellipse(frame, pt(hand[9]), (r, r), -90, 0, 360 * snap["progress"], PURPLE, 5, cv2.LINE_AA)
        put(frame, snap["candidate"], (int(hand[9][0]) - r, int(hand[9][1]) - r - 10), PURPLE, 0.6)
    if mode == "maestro":
        for a, b in zip(snap["trail"], snap["trail"][1:]):
            cv2.line(frame, pt(a), pt(b), PURPLE, 4, cv2.LINE_AA)
        if tip:
            cv2.circle(frame, pt(tip), 12, STATE_STYLE[snap["seg_state"]][1], 3, cv2.LINE_AA)

    if window:                     # in the web app the card's badge shows the mode
        put(frame, f"{mode.upper()} MODE", (16, 32), PURPLE, 0.8)
    if mode == "maestro":
        label, color = STATE_STYLE[snap["seg_state"]] if hand else ("SHOW YOUR HAND", RED)
        put(frame, label, (16, 64), color, 0.7)
    elif not hand:
        put(frame, "SHOW YOUR HAND", (16, 64), GREY, 0.7)
    if snap["result"]:
        put(frame, snap["result"][0], (16, 104), snap["result"][1], 1.0)
    if window:
        put(frame, "hold love-you sign or press m = switch mode   q = quit", (16, h - 72), GREY, 0.5, 1)
        if snap["socket"]:
            put(frame, snap["socket"][0], (16, h - 44), snap["socket"][1], 0.55, 1)
            put(frame, snap["server"], (16, h - 16), GREY, 0.55, 1)
    return frame


def main():
    args = parse_args()
    tracker = SkeletonTracker(args.hand, args.complexity)
    segmenter = GestureSegmenter()
    arm_classifier = GestureClassifier(f"{args.templates}/maestro", args.min_score, use_builtin=not args.no_builtin,
                                       recognizer=args.recognizer)
    poses = StaticPoseDetector()
    print(f"Loaded {len(arm_classifier.templates)} air gesture templates ({args.recognizer})")

    state = {"mode": args.mode, "requested": None, "server": ""}
    stream = FrameStream(port=args.stream_port).start()
    print(f"Camera preview: http://127.0.0.1:{args.stream_port}/stream")

    def on_message(message):        # runs on the socket thread
        data = message.get("data", {})
        if vision is not None:
            vision.on_message(message)      # calibration, ui_state (AR song, gaze calibration per user)
        if message.get("type") == "ui_state":
            stream.set_track(data.get("track"))     # /state, for the Unity / Vuforia scene
        if message.get("type") == "load_content":
            state["server"] = f"server: {data.get('screen')} / {data.get('action', '-')}"
        elif message.get("type") == "set_mode" and data.get("mode") in MODES:
            state["requested"] = data["mode"]

    vision = None
    client = None if args.no_socket else MaestroClient(args.host, args.port, on_message=on_message).start()

    def vision_send(msg_type, data):
        if client:
            client.send(msg_type, data)
        elif msg_type != "gaze_point":
            print(f"[vision] {msg_type} {data}")

    vision = Pipeline.build(vision_send, [n for n in STAGE_NAMES if not getattr(args, f"no_{n}")])
    # The Unity / Vuforia scene cannot open the webcam either: it reads this virtual camera.
    vcam = None if args.no_virtual_cam or args.video else VirtualCam()
    was_connected = False

    def set_mode(mode):
        if mode == state["mode"]:
            return
        state["mode"] = mode
        segmenter.reset()
        print(f"--- {mode} mode ---")
        if client:
            client.send("mode_changed", {"mode": mode})

    def emit(name, mode, duration, score=None):
        print(f"[{mode}] {name}" + (f"  score {score:.2f}" if score is not None else ""))
        if client:
            data = {"gesture": name, "mode": mode, "duration_ms": int(duration * 1000)}
            if mode == "maestro":
                data.update(score=round(score, 3), hand=args.hand)
            client.send("gesture_detected", data)

    # The camera is read on its own thread: MediaPipe always gets the newest
    # frame (no backlog), and the preview streams every frame with the latest
    # tracking drawn on it, instead of only the frames MediaPipe finished.
    overlay = {"snap": None}

    def on_frame(raw):              # runs on the camera thread
        if vcam:
            vcam.send(raw)          # raw: not mirrored, nothing drawn on it
        stream.frame_size = (raw.shape[1], raw.shape[0])
        snap = overlay["snap"]
        if snap and stream.ready():
            frame = raw.copy()
            stream.ar_overlay.draw(frame)       # the Unity / Vuforia objects, before mirroring
            stream.publish(vision.draw(render(frame, snap, tracker, False)))

    cap = PacedVideo(args.video) if args.video else cv2.VideoCapture(args.camera)
    camera = CameraReader(cap, on_frame).start()
    vision.start(camera)
    present, last_seen = None, 0.0
    last_result, last_result_t = None, 0.0
    seq = 0
    try:
        while True:
            raw, seq = camera.next_frame(seq)
            if raw is None:
                if camera.failed:
                    break
                continue
            now = time.monotonic()
            results, body = tracker.process(raw)

            if state["requested"]:
                set_mode(state["requested"])
                state["requested"] = None
            if client and client.connected and not was_connected:
                client.send("mode_changed", {"mode": state["mode"]})
            if was_connected and not client.connected:
                stream.set_track(None)      # server gone: /state must not keep saying "playing"
            was_connected = bool(client and client.connected)

            # Presence (context input): someone in front of the camera or not.
            if body or results.hand_px:
                last_seen = now
            is_present = bool(body or results.hand_px) or (present and now - last_seen < ABSENT_AFTER)
            if is_present != present:
                present = is_present
                if client:
                    client.send("presence_changed", {"present": present})

            # Hand poses: always read, because the mode switch works in both modes.
            hand = results.main_hand()
            vision.hand_px = [tuple(p[:2]) for p in hand] if hand else None
            seen = classify_hand(hand) if hand else None
            if state["mode"] != "hand" and seen != MODE_SWITCH:
                seen = None
            fired = poses.update(now, seen, hand[0] if hand else None, hand_size(hand) if hand else None)
            if fired == MODE_SWITCH:
                set_mode("maestro" if state["mode"] == "hand" else "hand")
                last_result, last_result_t = None, now
            elif fired:
                emit(fired, "hand", poses.hold_time(fired))
                last_result, last_result_t = (fired, GREEN), now

            # Maestro mode: the index fingertip's path, classified by DollarPy.
            # The shoulders (Pose) give the gesture zone when the body is in view.
            stroke = None
            zone_y = None
            tip = hand[INDEX_TIP][:2] if hand else None
            if state["mode"] == "maestro":
                stroke = segmenter.update(now, tip, body.shoulder_mid if body else None,
                                          body.shoulder_width if body else None,
                                          scale=FINGER_SCALE * hand_size(hand) if hand else None)
                if body:
                    zone_y = int(body.shoulder_mid[1] + segmenter.cfg.zone_below_shoulders * body.shoulder_width)
            else:
                segmenter.update(now, None)
            if stroke:
                match = arm_classifier.classify(stroke)
                last_result_t = now
                if match.accepted:
                    emit(match.name, "maestro", stroke.duration, match.score)
                    last_result = (f"{match.name}  {match.score:.2f}", GREEN)
                else:
                    print(f"rejected     best {match.name} {match.score:.2f}")
                    last_result = (f"not sure ({match.name}? {match.score:.2f})", AMBER)

            # What to draw: a snapshot, so the camera thread never sees half an update.
            socket_line = None
            if client:
                socket_line = ("socket: connected", GREEN) if client.connected else ("socket: waiting for server", AMBER)
            snap = {
                "results": results, "hand": hand, "tip": tip, "mode": state["mode"], "zone_y": zone_y,
                "fingers": finger_states(hand) if hand else None,
                "candidate": poses.candidate, "progress": poses.progress,
                "trail": list(segmenter.points), "seg_state": segmenter.state,
                "result": last_result if last_result and now - last_result_t < RESULT_SHOW_FOR else None,
                "socket": socket_line, "server": state["server"],
            }
            overlay["snap"] = snap

            if not args.window:
                continue
            cv2.imshow("Maestro - gestures", vision.draw(render(raw.copy(), snap, tracker, True)))
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break
            if key == ord("m"):
                set_mode("maestro" if state["mode"] == "hand" else "hand")
    except KeyboardInterrupt:
        pass
    finally:
        vision.stop()
        camera.stop()
        if vcam:
            vcam.close()
        cap.release()
        cv2.destroyAllWindows()
        stream.close()
        tracker.close()
        if client:
            client.close()


if __name__ == "__main__":
    main()
