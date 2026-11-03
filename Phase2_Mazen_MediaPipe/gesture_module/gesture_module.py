"""Maestro gesture module: MediaPipe -> gestures -> socket.

Two modes:
  hand mode (default) - static hand poses (MediaPipe Hands, finger states):
                        open palm, fist, thumbs, pointing. Hold a pose
                        still until its ring fills.
  Maestro mode        - draw in the air with your index fingertip
                        (MediaPipe Hands + DollarPy): hold still until
                        READY, then draw the gesture (swipe, circle, check,
                        Z). A swipe ends as soon as the finger heads back,
                        so you can swipe and return in one movement.
Hold the "love you" sign (thumb, index and pinky up) to switch modes.

The camera preview is streamed to the web app's tracking card
(http://127.0.0.1:8766/stream); --window also opens it here.

Run:  python gesture_module.py              (connects to 127.0.0.1:65434)
      python gesture_module.py --no-socket  (camera + recognition only)
      python gesture_module.py --window     (also show the OpenCV window; keys m = mode, q = quit)
Stop with Ctrl+C.
"""
import argparse
import time

import cv2

from gesture_recognizer import GestureClassifier, GestureSegmenter
from hand_poses import (FINGER_NAMES, INDEX_TIP, MODE_SWITCH, StaticPoseDetector, classify_hand, finger_states,
                        hand_size)
from skeleton_tracker import SkeletonTracker
from socket_client import MaestroClient
from video_stream import FrameStream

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
    p.add_argument("--mode", choices=MODES, default="hand", help="mode to start in")
    p.add_argument("--hand", choices=["right", "left"], default="right", help="arm used in Maestro mode")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=65434)
    p.add_argument("--no-socket", action="store_true", help="run without connecting to the server")
    p.add_argument("--complexity", type=int, choices=[0, 1, 2], default=1, help="Pose model size (2 = slowest)")
    p.add_argument("--min-score", type=float, default=0.40, help="DollarPy score needed for an arm gesture")
    p.add_argument("--templates", default="recorded_templates", help="folder of recorded arm templates")
    p.add_argument("--no-builtin", action="store_true", help="use only recorded arm templates")
    p.add_argument("--window", action="store_true", help="also show the preview in an OpenCV window")
    p.add_argument("--stream-port", type=int, default=8766, help="port of the preview stream for the web app")
    return p.parse_args()


def put(frame, text, org, color, scale=0.6, thickness=2):
    cv2.putText(frame, text, org, cv2.FONT_HERSHEY_SIMPLEX, scale, (0, 0, 0), thickness + 3, cv2.LINE_AA)
    cv2.putText(frame, text, org, cv2.FONT_HERSHEY_SIMPLEX, scale, color, thickness, cv2.LINE_AA)


def pt(p):
    return int(p[0]), int(p[1])


def main():
    args = parse_args()
    tracker = SkeletonTracker(args.hand, args.complexity)
    segmenter = GestureSegmenter()
    arm_classifier = GestureClassifier(f"{args.templates}/maestro", args.min_score, use_builtin=not args.no_builtin)
    poses = StaticPoseDetector()
    print(f"Loaded {len(arm_classifier.templates)} arm gesture templates")

    state = {"mode": args.mode, "requested": None, "server": ""}

    def on_message(message):        # runs on the socket thread
        data = message.get("data", {})
        if message.get("type") == "load_content":
            state["server"] = f"server: {data.get('screen')} / {data.get('action', '-')}"
        elif message.get("type") == "set_mode" and data.get("mode") in MODES:
            state["requested"] = data["mode"]

    client = None if args.no_socket else MaestroClient(args.host, args.port, on_message=on_message).start()
    stream = FrameStream(port=args.stream_port).start()
    print(f"Camera preview: http://127.0.0.1:{args.stream_port}/stream")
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

    cap = cv2.VideoCapture(args.camera)
    present, last_seen = None, 0.0
    last_result, last_result_t = None, 0.0
    try:
        while cap.isOpened():
            ok, raw = cap.read()
            if not ok:
                break
            now = time.monotonic()
            results, body = tracker.process(raw)
            tracker.draw(raw, results)
            frame = cv2.flip(raw, 1)
            h, w = frame.shape[:2]

            if state["requested"]:
                set_mode(state["requested"])
                state["requested"] = None
            if client and client.connected and not was_connected:
                client.send("mode_changed", {"mode": state["mode"]})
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
            tip = hand[INDEX_TIP][:2] if hand else None
            if state["mode"] == "maestro":
                stroke = segmenter.update(now, tip, body.shoulder_mid if body else None,
                                          body.shoulder_width if body else None,
                                          scale=FINGER_SCALE * hand_size(hand) if hand else None)
                if body:
                    zone_y = int(body.shoulder_mid[1] + segmenter.cfg.zone_below_shoulders * body.shoulder_width)
                    cv2.line(frame, (0, zone_y), (w, zone_y), PURPLE, 1, cv2.LINE_AA)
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

            # --- drawing ---
            if hand:
                # Which fingers the module sees as extended (green) or curled (grey).
                for i, (letter, up) in enumerate(zip(FINGER_NAMES, finger_states(hand))):
                    c = (w - 170 + i * 32, 30)
                    cv2.circle(frame, c, 13, GREEN if up else GREY, -1 if up else 2, cv2.LINE_AA)
                    put(frame, letter, (c[0] - 7, c[1] + 6), (255, 255, 255), 0.5, 1)
            if hand and poses.candidate:
                # Hold ring (Phase 1 dwell ring) around the palm.
                r = int(hand_size(hand) * 1.1)
                cv2.ellipse(frame, pt(hand[9]), (r, r), -90, 0, 360 * poses.progress, PURPLE, 5, cv2.LINE_AA)
                put(frame, poses.candidate, (int(hand[9][0]) - r, int(hand[9][1]) - r - 10), PURPLE, 0.6)
            if state["mode"] == "maestro":
                for a, b in zip(segmenter.points, segmenter.points[1:]):
                    cv2.line(frame, pt(a), pt(b), PURPLE, 4, cv2.LINE_AA)
                if tip:
                    cv2.circle(frame, pt(tip), 12, STATE_STYLE[segmenter.state][1], 3, cv2.LINE_AA)

            if args.window:                     # in the web app the card's badge shows the mode
                put(frame, f"{state['mode'].upper()} MODE", (16, 32), PURPLE, 0.8)
            if state["mode"] == "maestro":
                label, color = STATE_STYLE[segmenter.state] if hand else ("SHOW YOUR HAND", RED)
                put(frame, label, (16, 64), color, 0.7)
            elif not hand:
                put(frame, "SHOW YOUR HAND", (16, 64), GREY, 0.7)
            if last_result and now - last_result_t < RESULT_SHOW_FOR:
                put(frame, last_result[0], (16, 104), last_result[1], 1.0)
            stream.publish(frame)
            if not args.window:
                continue
            put(frame, "hold love-you sign or press m = switch mode   q = quit", (16, h - 72), GREY, 0.5, 1)
            if client:
                status, c = ("socket: connected", GREEN) if client.connected else ("socket: waiting for server", AMBER)
                put(frame, status, (16, h - 44), c, 0.55, 1)
                put(frame, state["server"], (16, h - 16), GREY, 0.55, 1)

            cv2.imshow("Maestro - gestures", frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break
            if key == ord("m"):
                set_mode("maestro" if state["mode"] == "hand" else "hand")
    except KeyboardInterrupt:
        pass
    finally:
        cap.release()
        cv2.destroyAllWindows()
        stream.close()
        tracker.close()
        if client:
            client.close()


if __name__ == "__main__":
    main()
