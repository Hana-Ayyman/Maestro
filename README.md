# Maestro - HCI Project
Maestro – a Spotify-style music player you control entirely touch-free with hand gestures (MediaPipe), physical objects shown to the webcam, and voice as a backup.

> **Phase II update.** Objects and voice were Phase 1 design and are out of scope for Phase II (see [`docs/context-rules.md` §7](docs/context-rules.md)). In Phase II, Maestro is controlled with **hand poses and arm gestures** (MediaPipe + DollarPy). Users sign in with their **phone over Bluetooth**, and the content changes with **context** (who is here, whether anyone is in front of the camera, the gesture mode, the current screen and the time of day).

> **Phase IV update (Dec 2026).** Maestro now also sees **objects** (YOLO11n + ByteTrack), **who you are** (face identification), **how you feel** (facial expression) and **where you look** (gaze, with a heatmap), floats an **AR vinyl record** above your cup, and classifies arm and object paths with the **$1 recognizer**. Every context changes the look of the interface (time of day, gender, mood, object, age), and playlists are created, updated and deleted by context through a real **backend**. The experiment tooling and ANOVA analysis are included. Rubric map: [`RUBRIC-PHASE4.md`](RUBRIC-PHASE4.md).

Phase 1 report: [`Maestro - Phase 1 - HCI Project.pdf`](Maestro%20-%20Phase%201%20-%20HCI%20Project.pdf). Phase II progress and open tasks: [`TASKS.md`](TASKS.md).

## How it works

Each part is a separate program. They all talk through one socket server: TCP `127.0.0.1:65434`, one JSON object per line (format in [`docs/message-format.json`](docs/message-format.json)).

```
 webcam ──► Gesture module ──┐ gesture_detected, mode_changed, presence_changed
 (Mazen)                     │
 phones ──► Bluetooth module ┤ user_discovered, user_lost
 (Adel)                      ▼
                       Socket server ◄──► Context module    gestures + context ──► load_content
                         (Ahmed)          (Marwan)
                             ▲
                             │ load_content ▼   ▲ set_mode, ui_state
                         UI bridge (TCP ⇄ WebSocket) ◄──► Web app (browser)
                                   (Hana)
```

- **Two gesture modes.**
  - **Hand mode** (default): hold a hand pose still for 0.5 s.
  - **Maestro mode**: draw a shape in the air with your index finger, classified by DollarPy.

  Hold 🤟 for 1.5 s to switch modes. The full list is in [`docs/gestures.md`](docs/gestures.md).
- **Gestures carry no user.** The server attaches the current Bluetooth user to each gesture.
- **The UI only acts on `load_content`.** The context module decides what each gesture does on each screen ([`docs/context-rules.md`](docs/context-rules.md)). The web app also has a built-in copy of the rules, so it runs with no Python at all (Dev Simulator).

## Team and repository map

| Part | Owner | Folder | Rubric item |
|---|---|---|---|
| Web app (8 screens, 22 global states) + UI bridge | Hana | [`ui/`](ui/) | Implementation of Figma Interface |
| Gesture module: MediaPipe Hands/Pose + DollarPy | Mazen | [`gesture/`](gesture/) | Track Human Skeleton + Classify with DollarPy |
| Message format (agreement #2) | Mazen | [`docs/message-format.json`](docs/message-format.json) | Socket Programming |
| Socket server, shared socket client | Ahmed | [`server/`](server/), [`shared/`](shared/) | Socket Programming |
| Bluetooth module (user ID + discovery) | Adel | [`bluetooth/`](bluetooth/) | Use Bluetooth to Capture UserID and discover |
| Context rules / context module | Hana + Marwan | [`docs/context-rules.md`](docs/context-rules.md), [`context/`](context/) | Load Different Content based on Context |
| Scenario | Hana | [`docs/scenario.md`](docs/scenario.md) | Scenario |
| Survey & critical analysis | Adel | [`docs/survey-critical-analysis.md`](docs/survey-critical-analysis.md) | Survey & Critical Analysis |
| PACT analysis (Phase II update) | Marwan | [`docs/pact-analysis-phase2.md`](docs/pact-analysis-phase2.md) | PACT Analysis |
| **Phase IV:** camera stages (objects, face, emotion, gaze, AR, $1) | Mazen, Adel, Marwan, Hana | [`vision/`](vision/) | YOLO, $1, Face ID, Expression, Gaze, AR |
| **Phase IV:** backend (CRUD, experiment data) | Adel, Ahmed | [`backend/`](backend/) | CRUD content based on context |
| **Phase IV:** experiment analysis (ANOVA), protocol, heuristic evaluation | Adel, Hana | [`analysis/`](analysis/), [`docs/experiment/`](docs/experiment/), [`docs/heuristic-evaluation.md`](docs/heuristic-evaluation.md) | Experiments, ANOVA, Heuristic evaluation |

```
Maestro/
  requirements.txt   one Python environment for every module
  server/            socket server
  context/           context module
  gesture/           gesture module (camera, MediaPipe, DollarPy)
  bluetooth/         Bluetooth module
  shared/            socket client used by the gesture and Bluetooth modules
  ui/                web app, and ui/bridge/ (TCP <-> WebSocket)
  unity/             AR scene with Vuforia Engine: two printed cards, a record and a speaker (unity/README.md)
  docs/              scenario, PACT, survey, rubric, gestures, message format, context rules
```

The gesture, Bluetooth and UI folders have their own README with details.

## Quick start

After cloning, on Windows, double-click **`setup.bat`** once. It installs Python 3.12 and Node.js if they are missing (with winget, built into Windows), creates the Python environment, installs every package, and puts **Maestro** and **Stop Maestro** shortcuts on the desktop. Maestro needs Python 3.10–3.12 and Node 18+. By hand (any OS), see **[Setting up and running Maestro with an AI coding agent](#setting-up-and-running-maestro-with-an-ai-coding-agent)** below: the exact commands, in order. The web app also runs on its own, with a Dev Simulator panel that sends fake module messages:

```
cd ui && npm install && npm run dev        # http://localhost:5173
```

To run every module together on Windows, double-click **`start-maestro.bat`**: it opens each module in a minimised window, then the app in its own Chrome window. **`stop-maestro.bat`** closes it all. The manual steps are in [**How to run** in `TASKS.md`](TASKS.md#how-to-run).

## Setting up and running Maestro with an AI coding agent

**For teammates' AI agents** (Claude Code, Codex, Cursor and others) setting Maestro up on a teammate's own computer. Follow the steps in order and run the check at the end of each one before you go on. Commands are written for the repo root. Where Windows and macOS / Linux differ, both are given: use `.venv\Scripts\python` on Windows and `.venv/bin/python` on macOS / Linux.

### Read first

| File | Why |
|---|---|
| [`RUBRIC-PHASE4.md`](RUBRIC-PHASE4.md) | The 11 Phase IV items: where each is built, its tests, how it is shown at the demo |
| [`TASKS.md`](TASKS.md) | What is left for people to do, and who does it |
| [`docs/superpowers/progress.md`](docs/superpowers/progress.md) | Build log and every decision taken (the "Rulings"). Read it before changing anything. |
| [`docs/context-rules.md`](docs/context-rules.md), [`docs/message-format.json`](docs/message-format.json) | The agreed rules and socket messages between modules |

### Rules for agents

- **Python 3.10–3.12 only.** `mediapipe==0.10.21` has no wheel for 3.13+, and `bleak` needs 3.10+.
- **Never `pip install ultralytics` normally.** It pulls in `opencv-python`, which breaks the pinned `opencv-contrib-python` (`cv2` loses `FaceDetectorYN` / `FaceRecognizerSF`). Always use `--no-deps -r requirements-nodeps.txt`. If it already happened: `pip uninstall -y opencv-python opencv-python-headless` then `pip install --force-reinstall --no-deps opencv-contrib-python==4.11.0.86`.
- **Message format and gesture names are team agreements.** Changes must be additive (new types or fields only). Don't rename or remove anything in `docs/message-format.json`, `docs/gestures.md` or `docs/context-rules.md`.
- **Never commit** `.venv/`, `ui/node_modules/`, `vision/models/`, `data/`, face embeddings (`vision/face/enrolled/*.npy`) or recordings; `.gitignore` already excludes them. Faces are personal data and stay on the machine.
- **Never put fake data in a report.** `analysis/make_fake_data.py` output starts with `# FAKE` and is only for testing the script.
- **Only one program can use the webcam:** the gesture module. All camera features run inside it (`vision/pipeline.py`). Don't start a second camera program.
- **Work on a branch and open a PR into `main`.** Commit and push after each finished piece, so others can pick up the work.

### 1. Prerequisites

Python 3.10–3.12 and Node.js 18+ on PATH, and git. About 2.5 GB of free disk space (the Python environment is about 1.7 GB, the models about 170 MB). If the system drive is nearly full, set `PIP_CACHE_DIR` to another drive first.

```
python --version        # 3.10, 3.11 or 3.12
node --version          # v18 or newer
```

On Windows you can instead run **`setup.bat`** once: it does steps 2–4 and adds desktop shortcuts. Then skip to step 5.

### 2. Python environment

```
python -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip install --no-deps -r requirements-nodeps.txt
```

The order matters: CPU PyTorch first (a few hundred MB; the CUDA build is about 2.5 GB and isn't needed), then the rest, then Ultralytics without its dependencies.
**Check:** `.venv/bin/python -c "import mediapipe, cv2, ultralytics, fastapi, pingouin, bleak, websockets; print(cv2.__version__)"` prints `4.11.0`.

### 3. Camera models (about 170 MB)

```
.venv/bin/python scripts/get_models.py
```

This downloads YOLO11n, YuNet, SFace, FER+, the age and gender models, and a test photo into `vision/models/`. It is safe to run again: it skips files it already has. **Check:** it ends without `FAILED` lines.

### 4. Web app

```
cd ui && npm ci && cd ..
```

**Check:** `cd ui && npm run build` ends with `built in`.

### 5. Run the offline tests (no camera, phones or network needed)

```
.venv/bin/python -m pytest -q
```

**Check:** about 228 passed and none failed. It covers the server, backend, context module, gestures, every camera stage, the analysis and Bluetooth. Tests that need the models skip themselves if step 3 was not run.

### 6. Run Maestro

**Windows:** `start-maestro.bat` (and `stop-maestro.bat`). **Any OS, by hand:** one terminal per line, all from the repo root. Start order doesn't matter, because every module reconnects every 2 s.

```
.venv/bin/python server/server.py -v                       # socket server, TCP 127.0.0.1:65434
.venv/bin/python -m backend.app                            # backend, http://127.0.0.1:8000
.venv/bin/python context/context_module.py                 # context rules, themes, CRUD
.venv/bin/python ui/bridge/ui_bridge.py                    # browser <-> server, ws://127.0.0.1:8765
.venv/bin/python gesture/gesture_module.py                 # webcam: gestures + YOLO, face, emotion, gaze, AR
.venv/bin/python bluetooth/bluetooth_module.py             # phones (add --scanner mock without Bluetooth)
cd ui && npm run dev                                       # web app, http://localhost:5173
```

| Situation | Use |
|---|---|
| No webcam | `gesture/gesture_module.py --video <file.mp4>` reads a video at its real speed |
| Slow computer | Turn camera stages off: `--no-gaze --no-face --no-emotion --no-objects --no-ar` |
| No Bluetooth adapter | `bluetooth/bluetooth_module.py --scanner mock`, or sign in by face or by choosing a profile |
| Only the interface | `cd ui && npm run dev`. The **Dev Simulator** panel (right side) sends every module's messages; add `?bridge=off&backend=off` to the URL to use no Python at all |
| See the camera window | `gesture/gesture_module.py --window` |

**Check, all running:** the web app's tracking card (top right) says **"Server live · context live"** once a profile is chosen. The server window logs `hello` from `gesture`, `bluetooth`, `context` and `ui`.

### 7. One-time setup per person (on the demo laptop)

No commands: with Maestro running, open **Set up** in the app's sidebar.

- **Your face:** choose your profile and look at the camera. Maestro takes 5 photos and signs you in by face from then on. "Remove face" deletes them. (Until someone is enrolled the camera treats them as a guest, and a guest has no music.)
- **Calibrate gaze:** 9 dots, about 15 s.

Both need the gesture module running. `python -m vision.face.enroll --user U2 --from-dir photos/` still works for enrolling from photos.

### 8. Useful pages

| Page | What |
|---|---|
| `/setup` (sidebar → Set up) | Add or remove your face, and links to the three pages below |
| `/gallery` | Every screen and state, including the context themes (#23–#25) |
| `/calibrate` | Gaze calibration |
| `/heatmap` | Gaze heatmaps per screen, user and experiment condition |
| Sidebar → **Live heat** | Live gaze heat over the app itself: where you look gets warmer the longer you look (last 30 s, per screen; hidden during an experiment) |
| `/experiment` | Run an experiment session (protocol: [`docs/experiment/protocol.md`](docs/experiment/protocol.md)) |
| http://127.0.0.1:8000/docs | Backend API |

### 9. AR scene (Unity + Vuforia Engine)

The AR objects are a separate Unity scene: show one of two printed cards to the webcam and a record or a speaker sits on it. It is designed to read Maestro's camera through a virtual camera, so that it runs next to everything else. It needs OBS Studio, Unity 6 LTS and a free Vuforia license key: follow [`unity/README.md`](unity/README.md). The script compiles in Unity 6000.0.63f1 with Vuforia 11.4.4 and the scene is built, but **Play has not been pressed yet** (it needs a Vuforia license key), so Vuforia reading the virtual camera is still unverified; the first check is step 7 of that guide, which also lists two fallbacks for the camera. Maestro itself runs the same without OBS or Unity: the gesture window then prints one `virtual camera OFF` line.

### Troubleshooting

| Symptom | Fix |
|---|---|
| `AttributeError: module 'cv2' has no attribute 'FaceDetectorYN'` | `opencv-python` got installed next to the contrib build: see "Rules for agents" above |
| `vision: objects OFF (yolo11n.pt missing)` in the gesture window | Run step 3 |
| Tracking card says "changes not saved" | The backend isn't running: `.venv/bin/python -m backend.app` |
| Tracking card says "Calibrate gaze" | Sidebar → Set up → Calibrate gaze, with the gesture module running |
| Signed in as Guest with no music | Your face is not enrolled: sidebar → Set up → choose your profile |
| Gesture module exits immediately | The webcam is busy or missing: close other camera apps, or use `--video` |
| `No matching distribution found for mediapipe==0.10.21` | Python is 3.13 or newer: create `.venv` with 3.12 |
| Port already in use (65434, 8000, 8765, 8766, 5173) | A copy is already running: stop it (Windows: `stop-maestro.bat`) |
| Reset the music data between experiment participants | `.venv/bin/python -m backend.seed --reset` (keeps experiment data) |

