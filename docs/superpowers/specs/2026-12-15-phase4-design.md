# Maestro Phase IV: design

**Date:** 15 Dec 2026 · **Approved by:** Adel, in chat, 15 Dec 2026 · **Grading sheet:** `HCI Project (Phase IV) Fall 2026.docx`, 11 items, 15 pts.

## 1. Intent

Secure all 15 points of the Phase IV sheet by building **every** part of the system ourselves this phase: the socket server, the context module, the gesture module and all new Phase IV features. Each team member then reviews the folder they own. Phase II's UI, bridge and Bluetooth module stay and are extended, not rewritten.

**Lesson from Phase II (lost marks):** graders read "content based on context" as *the interface itself changes with context*. A female user gets a different colour theme from a male user; morning looks different from evening; emotion changes the look. So **every context signal must change something visible in the UI**, in addition to the playlists and greeting.

## 2. Goals, non-goals, anti-goals

**Goals**
- Every rubric item demonstrable live, and visible in `/gallery` without a camera.
- Each item lives in a folder an owner can review on its own.
- Every context signal → a visible theme change **and** a content change, both arriving as `load_content`.

**Non-goals**
- Cloud deployment, real music streaming, accounts and passwords.
- Re-doing Phase II's survey or PACT.

**Anti-goals (a failure even if it runs)**
- Fabricated experiment data in the report. The script is tested on clearly labelled fake data; the report holds only real sessions.
- The UI opening the camera or the socket directly (CLAUDE.md rule).
- Theme changes so subtle a grader can't see them.

## 3. Constraints

- Stack stays: React 18, TS, Vite, Tailwind, Zustand; Python 3.12 for modules. RTX 2060 on the dev PC (CUDA for YOLO). **No webcam on the dev PC**: vision code must also run from a video file (`--video`) and be unit-tested on synthetic landmarks and trajectories. The live test runs on a laptop with a camera.
- Socket: TCP `127.0.0.1:65434`, newline JSON, `hello` first (agreement #2). New message types are **additive**; existing ones don't change.
- UI acts only on `load_content`; everything else is feedback. Gaze points are the one high-rate stream, feedback-only (heatmap, highlight), throttled to 15 Hz.
- User IDs U1–U5 and `guest`, shared with `bluetooth_module/users.json`.
- Targets ≥ 64 px, feedback ≤ 100 ms, undo 3 s.

## 4. Approaches considered

| Approach | Trade-off | Verdict |
|---|---|---|
| **A. One vision process owns the webcam** and runs hands, pose, YOLO, face, emotion, gaze and the AR window, each in its own subpackage | One camera open, one frame loop, frames shared in memory. A crash takes down all vision features (mitigated: each stage is try/except-isolated and can be switched off by flag). | **Chosen** |
| B. Separate process per feature, frames shared over a local stream | Clean ownership, but fragile frame-sharing and 5× decode cost; Windows lets only one process open the camera. | Rejected |
| C. Vision in the browser (MediaPipe JS, ONNX web) | Breaks "UI never touches the camera"; YOLO too slow in browser. | Rejected |

## 5. Architecture

```
            ┌──────────── vision_module (owns webcam) ─────────────┐
            │ gestures/  objects/  face/  emotion/  gaze/  ar/     │──┐
            └──────────────────────────────────────────────────────┘  │
bluetooth_module ─────────────────────────────────────────────────────┤ TCP 65434
context_module (rules + theme + CRUD triggers) ──── REST ─── backend ─┤  server/
bridge/ui_bridge.py ── ws 8765 ── browser UI ── REST ─── backend ─────┘
```

- **`server/`** (Ahmed): asyncio TCP router. Tracks modules by `hello`; forwards each message to every other connected module (receivers ignore what they don't use). Logs every line to `server/logs/` for the demo and for experiments.
- **`vision_module/`**: one frame loop (OpenCV capture or `--video`), stages run per frame, each stage can be disabled by flag (`--no-gaze` …). Emits socket messages; shows a debug window with skeleton, boxes and track IDs, plus the AR window.
- **`context_module/`** (Marwan): the only producer of `load_content`. Holds session state (active user, presence, mode, time, object, emotion, demographics), applies rules R1–R9 and new R10–R16, computes the **theme**, and performs context-triggered CRUD through the backend.
- **`backend/`**: FastAPI + SQLite on `127.0.0.1:8000`, implementing the REST endpoints already named in `src/services/api.ts` JSDoc, plus rename, experiment logging and gaze-sample upload. Seeded from the same data as `src/mocks/`.
- **UI**: `api.ts` calls the backend; if it is unreachable, it falls back to the existing mocks (so `/gallery` and the Dev Simulator keep working with no Python running). The in-browser `mockContext.ts` mirrors the new rules and theme so the UI demos alone.

## 6. Rubric items and how each is built

### 6.1 CRUD content based on context (2 pts)
Each operation is triggered by context, shown with an undo toast, and persists in SQLite:

| Op | Context trigger | Effect |
|---|---|---|
| **Create** | Happy expression held ≥ 5 s while a song plays | Creates "Happy Moments" for that user if missing and adds the song. Toast "😊 You seem to enjoy this. Added to Happy Moments · ✊ Undo". |
| **Read** | Face identified / object detected / time of day | Loads that user's library; cup → Study Focus, bottle → Workout; time-of-day suggested playlist. |
| **Update** | Time of day changes band, or first sign-in of the band | Renames and refills the user's mix: "Morning Mix" / "Afternoon Mix" / "Evening Mix" / "Night Mix", picking songs by mood tag. A **rename playlist** flow also exists in the UI (Library → playlist → Rename, on-screen keyboard). |
| **Delete** | Song skipped within 10 s while the face shows anger or disgust | Removes it from the current playlist ("Removed from Chill · ✊ Undo"). Guest data (queue, any guest playlist) is deleted when the guest's face leaves for 20 s. |

### 6.2 Context awareness service from the scenario (1 pt)
`context_module` runs the rules for real and logs each decision (`rule, inputs → load_content`). `docs/context-rules.md` gains R10–R16 and the theme table; `docs/scenario.md` gains steps for face sign-in, cup, emotion, gaze and AR so every rule is acted out.

New rules:
- **R10 Face sign-in**: `face_identified` for a registered user with no active user → R2 for them. With Bluetooth also present, the face confirms the phone (fused confidence shown on the tracking card).
- **R11 Unknown face** → Guest, with theme from estimated gender and age band.
- **R12 Object**: cup → Study Focus + "focus" theme variant; bottle → Workout + energetic variant; phone in view ≥ 2 s → pause ("Phone call? Paused").
- **R13 Emotion** → theme tint + suggested playlist (happy → Happy Moments / upbeat, sad → Comfort, angry → Calm, surprised/neutral → no change). Smoothed over 3 s, changes at most every 10 s.
- **R14 Gaze**: dwell ≥ 800 ms on a tile → highlight moves there; the looked-at tile grows; Home quick-picks reorder by accumulated attention on the next Home load.
- **R15 Age band**: estimated 60+ (or profile flag) → large-text, high-contrast theme (Phase 1 persona Karim).
- **R16 Object gesture**: a $1-recognised shape drawn with a tracked object (circle with a bottle/cup) → same action as the arm gesture.

### 6.3 Theme by context (cross-cutting, fixes the Phase II loss)
The context module sends `content.theme = {base, accent, tint, scale}`; the UI maps names to CSS variable sets in `src/config/themes.ts` (the only place theme colours live) and animates the change over 600 ms.

| Signal | Theme part | Values |
|---|---|---|
| Time of day | `base` (background, panels) | morning: warm light-dark slate with amber glow; afternoon: bright neutral; evening: the mockups' `#0E0F14` purple night; night: near-black, dimmed, warm low-blue |
| Gender (profile for U1–U5, estimated for guests) | `accent` | female: rose/pink family; male: blue/teal family; unknown: the mockups' purple |
| Emotion | `tint` | happy: golden glow; sad: soft blue; angry: calming green; surprised: violet pulse; neutral: none |
| Object | `tint` override while present | cup: coffee/amber "focus" (sidebar dims); bottle: energetic orange |
| Age band 60+ | `scale` | text ×1.25, targets ×1.2, higher contrast |

Gesture purple stays for gesture feedback only when the accent isn't purple? **Rule kept from CLAUDE.md:** gesture-related elements (highlight, hint chips, tracking card gesture glow) stay `#7C5CFF` in every theme, so gesture feedback is always recognisable; OK green stays `#3DDC97`. The theme changes backgrounds, panels, logo, headings, tiles, player bar and the art glow.

### 6.4 Display AR object (2 pts)
`vision_module/ar/`: a 3D vinyl record (disc + label as a mesh), spinning at the current track's play state, with the song title and artist rendered on its label. It is anchored above the tracked cup/bottle (YOLO box, with ByteTrack ID so it stays on the same object), else above the open hand (MediaPipe landmarks). Perspective from a pinhole camera model (`cv2.projectPoints`) with the anchor's depth estimated from box size, so it scales as the object moves closer. Shown in the vision window ("Maestro AR"), and the AR frames are also streamed as MJPEG on `127.0.0.1:8090/ar.mjpg` so the UI tracking card can show the live AR view. The vision module learns the current song from `ui_state` (extended with `track`).

### 6.5 YOLO detection and tracking (1 pt)
Ultralytics YOLO11n, `model.track(persist=True, tracker="bytetrack.yaml")`, CUDA when available, every 2nd frame. Classes used: cup, bottle, cell phone (COCO). Sends `object_detected {label, track_id, bbox, conf}` on enter, `object_lost` on leave (1 s grace). Track IDs drawn in the debug window.

### 6.6 $1 action recognition for objects and skeleton (1 pt)
`vision_module/dollar/one_dollar.py`: our own implementation of the $1 Unistroke Recognizer (Wobbrock et al. 2007: resample to 64 points, rotate by indicative angle, scale to square, translate, golden-section search). Templates: circle, check, z, swipe ×4 (swipes: $1 shape "line" + measured direction). Two users of it:
- **Skeleton:** Maestro mode wrist path from MediaPipe Pose (replaces Phase II's DollarPy/$P).
- **Objects:** the centre path of a tracked YOLO object → `object_gesture {label, track_id, gesture, score}`.
Recorded templates can be added per user with a record script.

### 6.7 Face identification for user ID (1 pt)
OpenCV YuNet (detect) + SFace (128-d embedding), cosine match against enrolled embeddings in `vision_module/face/enrolled/<U#>/*.jpg` (enroll script captures 5 photos or takes files). Threshold 0.363 (SFace default). Sends `face_identified {user_id | "unknown", score, gender, age_band}` when stable for 1 s, `face_lost` after 3 s. Gender and age from OpenCV DNN age/gender models (Levi & Hassner), used only for guests and shown as "estimated".

### 6.8 Facial expression + adaptive interface (1 pt)
FER+ ONNX (8 classes) on the YuNet face crop, every 3rd frame, exponential smoothing over ~3 s. Sends `emotion_changed {emotion, confidence}` only when the dominant emotion changes and holds. Adaptation via R13 (theme tint + suggestion + Create/Delete triggers in 6.1). The tracking card shows the current emotion chip.

### 6.9 Gaze tracking heatmap + adaptive interface (2 pts)
MediaPipe Face Landmarker iris landmarks → eye-in-head features (iris position relative to eye corners, both eyes) + head pose → 2nd-order polynomial regression to stage coordinates (1440×900), fitted from a **9-point calibration** run in the UI (`/calibrate`: dots appear, vision module records features, fit is saved per user). Sends `gaze_point {x, y, conf}` at 15 Hz. One-euro filter for smoothing.
- **Heatmap:** the UI accumulates points per screen (and posts them to the backend); `/heatmap` renders a Gaussian heatmap over a live screenshot-like render of each screen, per user and per experiment condition; images can be exported for the report.
- **Adaptive:** R14 (dwell → highlight, looked-at tile grows, quick-picks reorder by attention).

### 6.10 Record experiments for 10 users (1 pt)
- `docs/experiment/protocol.md`: hypothesis, design, tasks, procedure, consent form, SUS sheet, data handling.
- Design: **one-way repeated-measures**, factor **input method** with 3 levels: Hand mode, Maestro mode, Gaze + 👍. 10 participants, order by Latin square (3 orders, balanced across 10 as 4/3/3). 4 tasks per condition: play a named playlist, set volume to a target, add a named song to a playlist, delete and undo.
- `/experiment` page in the UI: participant ID, condition, task prompt, auto start/stop on task success, error counting (wrong actions, undo uses), writes rows to the backend (`POST /experiments/trials`) → `data/experiments/trials.csv`. SUS entered after each condition on the same page.
- Recording: the server log plus optional OBS screen recording; consent covers it.

### 6.11 ANOVA results (2 pts)
`analysis/anova.py` (pandas + pingouin + matplotlib): per DV (task time, errors, SUS), Shapiro–Wilk per condition, Mauchly's sphericity (Greenhouse–Geisser correction if violated), one-way RM-ANOVA (F, df, p, partial η²), Bonferroni-corrected paired post-hoc tests, descriptive table, box plots. Friedman test as non-parametric fallback when normality fails. Outputs `docs/experiment/results.md` sections and figures. Tested on `analysis/fake_trials.csv` marked FAKE, never used in the report.

### 6.12 Heuristic evaluation (1 pt)
`docs/heuristic-evaluation.md`: Nielsen's 10 heuristics applied to our real screens (screenshots taken from the running app), each finding with heuristic, location, severity 0–4, evidence and fix. Evaluator 1 = this pass (marked as such); a template section for evaluators 2–3 (teammates); a merged severity table. Severity ≥ 3 issues are fixed in the app and shown before/after.

## 7. Message additions (additive to agreement #2)

| Type | Source | Data |
|---|---|---|
| `object_detected` / `object_lost` | vision | `label, track_id, bbox[x,y,w,h], conf` |
| `object_gesture` | vision | `label, track_id, gesture, score` |
| `face_identified` / `face_lost` | vision | `user_id, score, gender, age_band, estimated` |
| `emotion_changed` | vision | `emotion, confidence` |
| `gaze_point` | vision | `x, y, conf, screen` |
| `calibration` | ui ↔ vision | `phase: start/point/done, x, y` |
| `ui_state` (extended) | ui | adds `track {title, artist, playing}`, `focus_id` |
| `load_content.content` (new keys) | context | `theme`, `emotion`, `object`, `refresh`, `toast`, `attention` |

The `source` enum gains `vision` (the gesture stage keeps sending `gesture_detected` with source `gesture` for compatibility).

## 8. Folder ownership (for review)

| Owner | Reviews |
|---|---|
| Mazen | `vision_module/gestures/`, `vision_module/dollar/`, `vision_module/objects/` |
| Ahmed | `server/`, message additions §7 |
| Marwan | `context_module/`, `docs/context-rules.md` R10–R16, theme table |
| Adel | `vision_module/face/`, `bluetooth_module/` fusion, `analysis/`, `docs/experiment/` |
| Hana | UI changes (themes, heatmap, calibration, experiment page, rename, gallery), `vision_module/ar/`, `vision_module/gaze/`, heuristic evaluation |

## 9. Left to the builder

Exact colour values per theme (must pass WCAG AA for text), template recordings for $1, YOLO frame skipping, file layout inside each package, and test structure.
