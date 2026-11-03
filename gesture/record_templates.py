"""Record your own DollarPy templates for Maestro mode (arm gestures).

Run:  python record_templates.py
Press 1-7 to choose the gesture, then perform it the normal way (raise hand,
hold still until READY, draw, stop). Each captured stroke is saved to
recorded_templates/maestro/<gesture>_NN.json and is picked up by
gesture_module.py. Aim for 3-5 samples per gesture.
Keys: 1-7 = choose gesture, u = undo last save, q = quit.
(Hand poses need no templates: they are read from the finger states.)
"""
import argparse
import time
from pathlib import Path

import cv2

from gesture_module import GREEN, GREY, PURPLE, STATE_STYLE, pt, put
from gesture_recognizer import GESTURES, GestureSegmenter, save_recorded
from skeleton_tracker import SkeletonTracker


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--camera", type=int, default=0)
    p.add_argument("--hand", choices=["right", "left"], default="right")
    p.add_argument("--out", default="recorded_templates/maestro")
    args = p.parse_args()

    tracker = SkeletonTracker(args.hand)
    segmenter = GestureSegmenter()
    current = GESTURES[0]
    saved = []
    last_points, note = None, ""
    cap = cv2.VideoCapture(args.camera)
    try:
        while cap.isOpened():
            ok, raw = cap.read()
            if not ok:
                break
            results, body = tracker.process(raw)
            tracker.draw(raw, results)
            frame = cv2.flip(raw, 1)

            if body:
                stroke = segmenter.update(time.monotonic(), body.wrist, body.shoulder_mid, body.shoulder_width)
            else:
                stroke = segmenter.update(time.monotonic(), None)
            if stroke:
                path = save_recorded(args.out, current, stroke)
                saved.append(path)
                last_points, note = stroke.points, f"saved {path.name}"
                print(note)

            for pts, color in ((segmenter.points, PURPLE), (last_points or [], GREEN)):
                for a, b in zip(pts, pts[1:]):
                    cv2.line(frame, pt(a), pt(b), color, 3, cv2.LINE_AA)

            count = len(list(Path(args.out).glob(f"{current}_*.json")))
            label, color = STATE_STYLE[segmenter.state]
            put(frame, f"recording: {current}  ({count} saved)", (16, 32), PURPLE, 0.8)
            put(frame, label, (16, 66), color, 0.7)
            put(frame, note, (16, 98), GREEN, 0.6, 1)
            keys = "  ".join(f"{i + 1}={g}" for i, g in enumerate(GESTURES))
            put(frame, keys, (16, frame.shape[0] - 16), GREY, 0.45, 1)
            cv2.imshow("Maestro - record templates", frame)

            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break
            if ord("1") <= key < ord("1") + len(GESTURES):
                current = GESTURES[key - ord("1")]
                last_points, note = None, ""
            elif key == ord("u") and saved:
                path = saved.pop()
                path.unlink(missing_ok=True)
                last_points, note = None, f"deleted {path.name}"
    finally:
        cap.release()
        cv2.destroyAllWindows()
        tracker.close()


if __name__ == "__main__":
    main()
