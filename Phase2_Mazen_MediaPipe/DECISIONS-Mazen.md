# Phase 2: decisions from Mazen's side

The gesture module is done (MediaPipe skeleton tracking + DollarPy + socket client). To keep things moving, I locked the two agreements I'm part of. Details are in `gestures.md` and `message-format.json`. Tell me if anything blocks you.

## Everyone

- **Socket format.** TCP, **one JSON object per line** (newline-delimited, UTF-8), not pickle as in the lab. JSON can be read by any language, including the C# / web UI. Default address: `127.0.0.1:65434`.
- **Every message** looks like `{"type", "source", "ts", "data"}`. `ts` is Unix time in seconds.
- **Message types:** `hello`, `gesture_detected`, `mode_changed`, `set_mode`, `presence_changed`, `user_discovered`, `user_lost`, `load_content`. Each module sends `hello` first, right after connecting.
- **Gestures carry no user.** The server pairs each gesture with the current user from Bluetooth.

## Ahmed (server)

- **From me:** `hello`, `gesture_detected`, `mode_changed`, `presence_changed`.
- **From Adel:** `user_discovered`, `user_lost`.
- **To the UI:** route `load_content`. Pass `set_mode` from the UI on to me.
- `gesture_module/mock_server.py` is a small stub I used for testing. Feel free to borrow the line-reading loop, but the real server is yours.
- My client reconnects on its own every 2 s, so start order doesn't matter.

## Adel (Bluetooth)

- `user_discovered` data: `user_id` (e.g. `"U3"`), `device_address`, and optionally `name`, `device_name` and `rssi`.
- `user_lost` data: `user_id`, and optionally `device_address`.

## Marwan (context) and Hana (UI)

- **Two gesture modes:**
  - **Hand mode (default):** static hand poses, held still for 0.5 s and read from which fingers are extended. These are `open_palm`, `fist`, `thumb_up`, `thumb_down`, `thumb_left`, `thumb_right`, `point_up` and `point_down`. They are close to the Phase 1 design, so most of the Figma screens stay valid.
  - **Maestro mode (fun mode):** conduct with your arm, classified with DollarPy. These are `swipe_left`, `swipe_right`, `swipe_up`, `swipe_down`, `circle`, `check` and `z`. This mode also covers the rubric's "classify the movement".
- **Switching modes:** hold 🤟 for 1.5 s. The UI can also send `set_mode {mode}`, and I announce every switch with `mode_changed {mode}`. Hana, a mode badge next to the webcam indicator would be nice.
- **Changes from Phase 1:**
  - Thumb left/right means next/previous (instead of swipes).
  - Pointing up/down means volume (instead of pinch).
  - 🤟 now switches mode, so help needs another way in (voice, or pointing at the help button).
  - Please update the hint strip and the help screen.
- **Suggested default actions** are in `gestures.md`. The mapping is yours to change in the context rules. `gesture_detected` includes `mode`, so the same action can be mapped differently per mode.
- **`load_content` data:** `screen` (one of `users`, `home`, `now_playing`, `search`, `library`, `playlist`, `add_to_playlist`, `help`), optional `user_id`, `action`, `content` and `trigger`.
- **Bonus context input:** `presence_changed {present: true/false}` when someone steps in or out of the camera view, for "nobody here → pause".

## Setup note

Current mediapipe (1.x) no longer ships `mp.solutions`. Install from `gesture_module/requirements.txt` (mediapipe 0.10.21, Python ≤ 3.12).
