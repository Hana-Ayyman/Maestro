# Maestro - HCI Project
Maestro – a Spotify-style music player you control entirely touch-free with hand gestures (MediaPipe), physical objects shown to the webcam, and voice as a backup.

> **Phase II update.** Objects and voice were Phase 1 design and are out of scope for Phase II (see [`docs/context-rules.md` §7](docs/context-rules.md)). In Phase II, Maestro is controlled with **hand poses and arm gestures** (MediaPipe + DollarPy). Users sign in with their **phone over Bluetooth**, and the content changes with **context** (who is here, whether anyone is in front of the camera, the gesture mode, the current screen and the time of day).

Phase 1 report: [`Maestro - Phase 1 - HCI Project.pdf`](Maestro%20-%20Phase%201%20-%20HCI%20Project.pdf). Phase II progress and open tasks: [`TASKS.md`](TASKS.md).

## How it works

Each part is a separate program. They all talk through one socket server: TCP `127.0.0.1:65434`, one JSON object per line (format in [`message-format.json`](Phase2_Mazen_MediaPipe/message-format.json)).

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

  Hold 🤟 for 1.5 s to switch modes. The full list is in [`gestures.md`](Phase2_Mazen_MediaPipe/gestures.md).
- **Gestures carry no user.** The server attaches the current Bluetooth user to each gesture.
- **The UI only acts on `load_content`.** The context module decides what each gesture does on each screen ([`docs/context-rules.md`](docs/context-rules.md)). Until that module is ready, the server has a simple fallback mapping, and the web app also has a built-in copy of the rules.

## Team and repository map

| Part | Owner | Folder | Rubric item |
|---|---|---|---|
| Web app (8 screens, 22 global states) + UI bridge | Hana | [`ui/`](ui/) | Implementation of Figma Interface |
| Gesture module: MediaPipe Hands/Pose + DollarPy | Mazen | [`Phase2_Mazen_MediaPipe/`](Phase2_Mazen_MediaPipe/) | Track Human Skeleton + Classify with DollarPy |
| Message format (agreement #2) | Mazen | [`Phase2_Mazen_MediaPipe/message-format.json`](Phase2_Mazen_MediaPipe/message-format.json) | Socket Programming |
| Socket server | Ahmed | [`Server - Ahmed/`](Server%20-%20Ahmed/) | Socket Programming |
| Bluetooth module (user ID + discovery) | Adel | [`bluetooth_module/`](bluetooth_module/) | Use Bluetooth to Capture UserID and discover |
| Context rules / context module | Hana + Marwan | [`docs/context-rules.md`](docs/context-rules.md) (module: to do) | Load Different Content based on Context |
| Scenario | Hana | [`docs/scenario.md`](docs/scenario.md) | Scenario |
| Survey & critical analysis | Adel | [`docs/survey-critical-analysis.md`](docs/survey-critical-analysis.md) | Survey & Critical Analysis |
| PACT analysis (Phase II update) | Marwan | to do | PACT Analysis |

Each module folder has its own README with setup details.

## Quick start

You need Node 18+ and Python 3.10–3.12. The web app runs on its own, with a Dev Simulator panel that sends fake module messages:

```
cd ui && npm install && npm run dev        # http://localhost:5173
```

To run every module together, follow [**How to run** in `TASKS.md`](TASKS.md#how-to-run).
