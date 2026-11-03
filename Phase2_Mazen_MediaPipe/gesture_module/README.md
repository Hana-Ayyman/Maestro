# Gesture module (Mazen)

Rubric item: *Track Human Skeleton using MediaPipe and Classify the movement using DollarPy*.

- **Hand mode (default):** webcam → MediaPipe Hands (21-point hand skeleton) → which fingers are extended → hand pose (fist, open palm, thumbs, pointing).
- **Maestro mode:** webcam → MediaPipe Hands → index fingertip path → DollarPy → air gesture (swipes, circle, check, Z). MediaPipe Pose (body skeleton) gives the gesture zone and presence.
- **Preview:** the annotated camera image is streamed to the web app's tracking card at `http://127.0.0.1:8766/stream` (local only). Add `--window` to also open it in an OpenCV window.
- Both send `gesture_detected` over the socket. Hold 🤟 for 1.5 s to switch modes.

## Setup

Python 3.9–3.12 (3.13+ has no wheel for this mediapipe version).

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```
python gesture_module.py --no-socket   # try it alone
python mock_server.py                  # test stub for the server (another terminal)
python gesture_module.py               # connects to 127.0.0.1:65434; stop with Ctrl+C
python gesture_module.py --window      # also show the preview window (m = mode, q = quit)
python record_templates.py             # record your own arm gesture templates
python test_hand_poses.py              # offline tests: hand poses
python test_recognizer.py              # offline tests: air gestures
python test_video_stream.py            # offline tests: preview stream
```

How to perform the gestures: see [../gestures.md](../gestures.md). Message format: see [../message-format.json](../message-format.json).

## Files

| File | What it does |
|---|---|
| `skeleton_tracker.py` | Runs MediaPipe Pose and Hands. Gives the body points and hand points in pixels (mirrored). |
| `hand_poses.py` | `classify_hand` (finger states → pose) and `StaticPoseDetector` (fires after a still 0.5 s hold, ignoring short glitches) |
| `gesture_recognizer.py` | `GestureSegmenter` (when an air gesture starts and ends) and `GestureClassifier` (DollarPy) |
| `templates.py` | Built-in arm gesture templates drawn from geometry |
| `gesture_module.py` | Main loop: camera, both modes, on-screen feedback, socket messages |
| `socket_client.py` | Newline-delimited JSON client with automatic reconnect |
| `video_stream.py` | Serves the preview to the web app as MJPEG on 127.0.0.1:8766 |
| `record_templates.py` | Records arm gesture templates to `recorded_templates/maestro/` |
| `mock_server.py` | **Test stub only.** Prints messages and answers gestures with `load_content` |
| `test_hand_poses.py`, `test_recognizer.py`, `test_video_stream.py` | Offline tests |

## Notes

- Pose has only 3 rough points per hand and no finger joints, so its hand dots are hidden. The finger skeleton you see comes from MediaPipe Hands.
- Messages sent while the server is down are dropped on purpose, so a stale gesture never fires later.
- The module also sends `presence_changed` (someone appeared or left, with a 2 s delay before "left") and `mode_changed`. It accepts `set_mode` from the server or UI.
- The stock `dollarpy.Recognizer.recognize()` re-normalises every template on each call and inserts points into the template lists, so they grow over time. `CachedRecognizer` normalises copies once instead.
- The T I M R P circles in the top-right corner show which fingers are seen as extended, which helps when a pose is not picked up.
- Speed: a hand pose costs almost nothing to classify, and an air gesture takes about 30 ms, once per gesture. The camera is read on its own thread (`CameraReader`), so the preview keeps the camera's 30 fps while MediaPipe (about 35 ms a frame) works on the newest frame. Pose uses its light model (`--complexity 0`) by default, since it only gives the gesture zone and presence.
