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
  docs/              scenario, PACT, survey, rubric, gestures, message format, context rules
```

The gesture, Bluetooth and UI folders have their own README with details.

## Quick start

After cloning, on Windows, double-click **`setup.bat`** once. It installs Python 3.12 and Node.js if they are missing (with winget, built into Windows), creates the Python environment, installs every package, and puts **Maestro** and **Stop Maestro** shortcuts on the desktop. Maestro needs Python 3.10–3.12 and Node 18+. By hand: `python -m venv .venv`, activate it, `pip install -r requirements.txt`, then `npm install` in `ui/`. The web app also runs on its own, with a Dev Simulator panel that sends fake module messages:

```
cd ui && npm install && npm run dev        # http://localhost:5173
```

To run every module together on Windows, double-click **`start-maestro.bat`**: it opens each module in a minimised window, then the app in its own Chrome window. **`stop-maestro.bat`** closes it all. The manual steps are in [**How to run** in `TASKS.md`](TASKS.md#how-to-run).
