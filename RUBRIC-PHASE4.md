# Maestro: Phase IV rubric map

Grading sheet: [`docs/HCI Project (Phase IV) rubric.docx`](docs/HCI%20Project%20(Phase%20IV)%20rubric.docx). It has 11 items worth 15 points. This file says, for each item: where it is built, who reviews it, how it is tested, how it is shown at the demo, and what is still to do.

| Field | Value |
|---|---|
| Project name | Maestro: Touch-Free Gesture Music Player |
| GitHub link | https://github.com/Hana-Ayyman/Maestro |
| Trello link | https://trello.com/b/1s3eL52Y/maestro |
| Team | 240095 Adel Ahmed · 240245 Hana Ayman · 246063 Mazen Ismail · 246069 Marwan Ismail · 249075 Ahmed Elnaggar |

Design: [`docs/superpowers/specs/2026-12-15-phase4-design.md`](docs/superpowers/specs/2026-12-15-phase4-design.md). Build log: [`docs/superpowers/progress.md`](docs/superpowers/progress.md).

**One rule runs through everything:** every context changes **how the interface looks**, not only what it shows (the lesson from Phase II). Time of day sets the base colours, the user's gender the accent, mood or the object in view the tint, and age the size (context-rules §8.3, gallery #23–#25).

## Items

| # | Item (pts) | Built in | Reviewer | Tests | Shown at the demo by | Still to do |
|---|---|---|---|---|---|---|
| 1 | **CRUD content based on the context (2)** | `backend/` (FastAPI + SQLite), `context/context_module.py` + `backend_client.py`, UI Rename (`ui/src/overlays/RenamePlaylist.tsx`), context confirm (`ContextConfirm.tsx`) | Marwan, Hana | `backend/test_backend.py` (14), `context/test_crud_phase4.py` (8) | **Create:** smile at a song for 5 s → Happy Moments created. **Read:** face / cup / time open your content. **Update:** at a time-band change the mix is renamed and refilled ("Evening Mix"); Rename by gestures. **Delete:** frown + skip → "Remove this song?" 👍; a guest's data is deleted when they leave. Scenario steps 16–25. | — |
| 2 | **Applying context awareness service from Scenario (1)** | `context/` (rules R1–R16, theme), [`docs/context-rules.md`](docs/context-rules.md) §8, [`docs/scenario.md`](docs/scenario.md) steps 16–25 | Marwan | `context/test_context.py` (29), `test_context_phase4.py` (18), `test_theme.py` (8) | Act out scenario steps 16–25; the server log shows each rule's `load_content` and its `trigger` | — |
| 3 | **Display AR object (2)** | [`unity/`](unity/README.md): a Unity scene with **Vuforia Engine**. Two printed cards are two image targets: a vinyl record lies on one, a speaker stands on the other, each locked to its card. The record spins and the speaker pulses while music plays; the label shows the song (`GET /state`). It reads the webcam through the gesture module's virtual camera (`gesture/video_stream.py`). The earlier OpenCV record (`vision/ar/vinyl.py`) is kept but off at the demo (`--no-ar`) | Hana | `gesture/test_video_stream.py` (virtual camera and `/state`, 7); `vision/ar/test_ar.py` (8, the earlier record) | In the Unity window: show card 1 → record on it; card 2 → speaker; both cards → both objects; rest a card on your palm and tilt it → the object stays on it | **Play has not been pressed yet** (the script compiles in Unity 6000.0.63f1 with Vuforia 11.4.4; the scene is built). Paste the Vuforia license key, print the cards, do the first check (`unity/README.md` step 7) |
| 4 | **Object detection & tracking using YOLO (1)** | `vision/objects/detector.py` (YOLO11n + ByteTrack) | Mazen | `vision/objects/test_objects.py` (10, including a real YOLO photo test and no ID switching) | Cup, bottle and phone get boxes with track IDs on the preview; `object_detected` / `object_lost` in the server log | Live check with a webcam |
| 5 | **Action recognition using $1 for objects and skeleton (1)** | `vision/dollar/one_dollar.py` (own $1 implementation); skeleton: `gesture/gesture_recognizer.py` (Maestro mode, default `one_dollar`); objects: `vision/objects/trajectories.py` | Mazen | `vision/dollar/test_one_dollar.py` (7, ≥ 97 % on 280 noisy samples), `gesture/test_recognizer.py` and `test_one_dollar_classifier.py` | Maestro mode: draw a circle with the fingertip → play / pause. Then draw a circle **with a bottle** → `object_gesture circle` → play / pause | Record a few templates per person with `gesture/record_templates.py` (optional) |
| 6 | **Capture user ID using Face Identification (1)** | `vision/face/identify.py` (YuNet + SFace; Levi–Hassner age / gender for unknown faces), `enroll.py` | Adel | `vision/face/test_face.py` (9) | Look at the camera → signed in with your theme (R10); an unknown person → themed guest (R11, R15) | **Enroll U1–U5** in the app: sidebar → Set up → choose your profile (`ui/src/screens/Setup.tsx`, `enrollment` messages) |
| 7 | **Facial expression + adaptive interface (1)** | `vision/emotion/ferplus.py` (FER+, smoothed), context R13 | Marwan, Hana | `vision/emotion/test_emotion.py` (6), `context/test_context_phase4.py` | Smile → golden tint and the Happy Moments suggestion; frown → calming green; the badge names the mood | Live check with a webcam |
| 8 | **Gaze tracking heatmap & adaptive interface (2)** | `vision/gaze/` (Face Mesh iris, 9-point calibration, One Euro, 15 Hz), UI `store/gaze.ts`, `/calibrate`, `/heatmap` | Hana | `vision/gaze/test_gaze.py` (7) | `/calibrate`, then look at a tile: it grows and the highlight jumps there after 0.8 s; 👍 opens it. Home orders quick picks by attention. `/heatmap` shows where people looked, per screen, user and condition. **Live:** sidebar → *Live heat* puts the heat over the app itself while you look: a glance is faint blue, about 3 s on one spot turns red, and it fades after 30 s (`ui/src/components/GazeHeat.tsx`) | Live calibration with a webcam |
| 9 | **Record experiments for 10 users (1)** | [`docs/experiment/protocol.md`](docs/experiment/protocol.md), consent form, SUS sheet; UI `/experiment` + on-stage task panel; backend stores the trials, SUS and gaze | Adel (everyone runs sessions) | Checked in the browser: tasks detected automatically, CSVs written | — | **Run the 10 sessions** (about 35 min each) |
| 10 | **Writing results of the experiments using ANOVA (2)** | `analysis/anova.py` (RM-ANOVA, Shapiro–Wilk, Mauchly + Greenhouse–Geisser, partial and generalized η², Bonferroni, Friedman, figures) | Adel | `analysis/test_anova.py` (9, on clearly labelled fake data) | `docs/experiment/results/results.md` + figures | **Run the script on the real CSVs** after the sessions |
| 11 | **Heuristic evaluation based on our app (1)** | [`docs/heuristic-evaluation.md`](docs/heuristic-evaluation.md): Nielsen's 10 and the four AI UX heuristics (Lecture 11), plus the eight VR / AR heuristics with the VR-HWI index; 24 findings with severities and before / after screenshots | Hana | — | Before / after: frown + skip used to delete silently, now asks (HE-01); light-theme Help text (HE-02) | **Evaluators 2 and 3** each fill in [`evaluator-form.md`](docs/heuristic-evaluation/evaluator-form.md), then merge into §5 and recompute the index |

## Shared constants (unchanged from Phase II, plus Phase IV)

| What | Value |
|---|---|
| Socket | TCP `127.0.0.1:65434`, newline JSON, `hello` first; Phase IV adds 8 message types, **additively** ([`docs/message-format.json`](docs/message-format.json)) |
| Backend | `http://127.0.0.1:8000` (`python -m backend.app`); the web app falls back to its mocks when it is off |
| Camera | One process owns the webcam: `gesture/gesture_module.py` runs the hand / Maestro gestures **and** the Phase IV stages (`vision/pipeline.py`) on their own thread; `--no-objects / --no-face / --no-emotion / --no-gaze / --no-ar`, `--video file` to test without a camera. It also republishes the raw frames as a virtual camera for the Unity / Vuforia scene (`--no-virtual-cam` to turn off) and serves what is playing at `http://127.0.0.1:8766/state` |
| Models | `python scripts/get_models.py` → `vision/models/` (git-ignored, about 170 MB) |
| Themes | `ui/src/config/themes.ts` (UI) and `context/theme.py` (context): base × accent × tint × scale; gesture feedback always `#7C5CFF` |

## Test summary (15 Dec 2026)

`pytest` from the repo root: **228 passed** (server, backend, context, gesture, vision, analysis, Bluetooth). `cd ui && npm run build` passes. An end-to-end run on a video clip had the server, backend, context module, UI bridge, gesture module with the camera stages, and the web app all live. A cup in the video → `object_detected` → Marwan's context → `load_content` (Study Focus, cup tint, Hana's theme) → the UI ([screenshot](docs/images/e2e-cup-opens-study-focus.jpg)).

**Not tested here (no webcam on the build PC):** live YOLO, face, emotion, gaze and AR with a real camera. Everything was tested on photos, a video clip and synthetic data. Do the live check on a laptop with a webcam before the demo.
