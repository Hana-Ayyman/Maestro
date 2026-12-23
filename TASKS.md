# Maestro: tasks

## Phase IV (15 pts): built, to be reviewed and run

Everything below is built and tested offline (see [`RUBRIC-PHASE4.md`](RUBRIC-PHASE4.md)). Each owner reviews their folder. What only people can do:

| # | Task | Who | Details |
|---|---|---|---|
| 1 | **Review your folder** | Everyone | Mazen: `vision/dollar`, `vision/objects`, `vision/pipeline.py`, `gesture/` changes. Adel: `vision/face`, `analysis/`, `docs/experiment/`, `backend/`. Marwan: `context/`, `docs/context-rules.md` §8. Hana: `ui/`, `vision/gaze`, `vision/ar`, `docs/heuristic-evaluation.md`. Ahmed: `server/`, `docs/message-format.json`. |
| 2 | **Live camera check** | Mazen (leads) | On a laptop with a webcam: `python scripts/get_models.py`, then `start-maestro.bat`. Check a cup (box + AR record), a smile (golden tint), `/calibrate` then look at a tile. |
| 3 | **Enroll faces** | Everyone | In the app: sidebar → **Set up** → choose your profile and look at the camera (5 photos each, on the demo laptop). |
| 4 | **Run the experiment (10 people)** | Everyone, Adel leads | [`docs/experiment/protocol.md`](docs/experiment/protocol.md): consent, `/calibrate`, `/experiment`, about 35 min each. |
| 5 | **ANOVA results** | Adel | Export the two CSVs, then run `python analysis/anova.py` (see [`analysis/README.md`](analysis/README.md)); paste `docs/experiment/results/results.md` into the report. |
| 6 | **Heuristic evaluators 2 and 3** | Two teammates | Fill in a copy of [`evaluator-form.md`](docs/heuristic-evaluation/evaluator-form.md) on your own, then merge into §5 of [`docs/heuristic-evaluation.md`](docs/heuristic-evaluation.md). |
| 7 | **Submission** | Everyone | Fill in the Phase IV sheet (project name, links, IDs, signatures). |
| 8 | **AR scene: set up Unity + Vuforia and do the first check** | Owner: to assign | Added 18 Dec 2026 after the project comments (Vuforia Engine; two objects on two surfaces). Follow [`unity/README.md`](unity/README.md): install OBS Studio and Unity 6000.0.63f1, run `unity/add_vuforia.py`, paste a free license key, print the two cards, then step 7 (the first run: the script compiles and the scene is built, but Play has not been pressed yet). |
| 9 | **Live heat check** | Hana | After `/calibrate`: sidebar → **Live heat**, look around a screen and check the heat follows your eyes. |

# Phase II tasks

Phase II rubric: 8 items, 10 points.

## Done

| Owner | Work | Rubric item | Where |
|---|---|---|---|
| Hana | **The app**: all 8 Phase 1 screens and 22 global states, built from Hana's mockups. Gesture navigation, both gesture modes, and context-based content. | Implementation of Figma Interface | [`ui/`](ui/) (mockups in [`ui/design/`](ui/design/)) |
| Hana | **UI bridge**, so the browser app can talk to the team's TCP server | Socket Programming (UI side) | [`ui/bridge/`](ui/bridge/) |
| Hana | **Scenario**: "Cooking dinner with Maestro", Phase II version, plus the Karim variant | Scenario | [`docs/scenario.md`](docs/scenario.md) |
| Hana + Marwan | **Context rules**: agreed R1–R9 and gestures-by-screen behavior; Marwan confirmed with no changes requested. | Load Different Content based on Context | [`docs/context-rules.md`](docs/context-rules.md) |
| Adel | **Bluetooth module**: finds registered phones, captures the user ID, and sends `user_discovered` / `user_lost`. 16 offline tests pass. | Use Bluetooth to Capture UserID and discover | [`bluetooth/`](bluetooth/) |
| Adel | **Survey & Critical Analysis**: the new Phase II try-out survey (15 questions, task script, SUS), its critique, comparison with existing products, critical analysis of Phase II and 18 references | Survey & Critical Analysis | [`docs/survey-critical-analysis.md`](docs/survey-critical-analysis.md), [`docs/survey/analyze_survey.py`](docs/survey/analyze_survey.py) |
| Mazen | **Gesture module** (was task 4): MediaPipe Hands (8 hand poses) and MediaPipe Pose + DollarPy (7 arm gestures), two modes switched with 🤟, plus `presence_changed`. 11 + 7 offline tests pass. | Track Skeleton + DollarPy | [`gesture/`](gesture/), [`docs/gestures.md`](docs/gestures.md), [`docs/gesture-decisions.md`](docs/gesture-decisions.md) |
| Mazen | **Message format** (agreement #2): the JSON schema with an example of each message | Socket Programming | [`docs/message-format.json`](docs/message-format.json) |
| Ahmed | **Socket server**: TCP `127.0.0.1:65434`, validates and routes by type, attaches the Bluetooth user to each gesture, replays state to late joiners. 8 offline tests pass. | Socket Programming | [`server/`](server/) |
| Mazen | **README for Phase II** (was task 11): overview, architecture, team and repository map | none | [`README.md`](README.md) |
| Mazen | **Message format update** (§6 of context-rules): added `ui_state` message type, new `load_content.action` values (`focus_up/down/left/right`, `select`, `pause`, `resume`), and `victory` gesture | Socket Programming | [`docs/message-format.json`](docs/message-format.json) |
| Ahmed + Mazen | **`ui_state` routing in the server**: the server now accepts `ui_state` from the UI and forwards it to the context module. 9 tests pass. | Socket Programming | [`server/server.py`](server/server.py) |
| Marwan | **Context module**: handles gesture, Bluetooth, presence and UI-state messages using the agreed context rules; includes 29 offline tests. | Load Different Content based on Context | [`context/`](context/) |
| Marwan | **Phase II PACT analysis**: documents how Phase II changes people, activities, context, and technology. | PACT Analysis (1 pt) | [`docs/pact-analysis-phase2.md`](docs/pact-analysis-phase2.md) |
| Everyone | **Simpler repository** (3 Nov 2026): one folder per module (`server/`, `context/`, `gesture/`, `bluetooth/`, `ui/`), shared docs in `docs/`, one socket client in `shared/`, one `requirements.txt`. Removed the two test servers and the server's out-of-date stand-in for the context module. | none | [`README.md`](README.md) |

## To do

| # | Task | Owner | Rubric item | Details |
|---|---|---|---|---|
| 1 | **Run the Phase II survey** | Adel | Survey & Critical Analysis | Create the Google Form from §2.3 of [`docs/survey-critical-analysis.md`](docs/survey-critical-analysis.md). At the demo, run the task script (§2.2) with each participant and fill in the observer sheet, then have them fill in the form. Save the export as `docs/survey/phase2-responses.csv` and write §4 from the real answers. Do not report numbers before then. |

| 2 | **Test Bluetooth with real phones** | Adel | Use Bluetooth | Use a laptop with Bluetooth, or a USB Bluetooth dongle. Follow the five demo steps in [`bluetooth/DESIGN.md` §7](bluetooth/DESIGN.md). |
| 3 | **Set up your phone for sign-in** | Everyone | Use Bluetooth | Install **nRF Connect**. In its Advertiser tab, advertise your name: **U1 Adel, U2 Hana, U3 Mazen, U4 Marwan, U5 Ahmed**, e.g. `MAESTRO-U2`. Keep the app open during the demo. |
| 4 | **Full integration test** | Ahmed (leads), everyone | All technical items | Run every module together (see "How to run") and act out the scenario steps 1–15 in [`docs/scenario.md`](docs/scenario.md). |
| 5 | **Prepare the submission** | Everyone | All | Put the Scenario, PACT and Survey into the Phase II report. Fill in the rubric sheet ([`docs/HCI Project (Phase II) rubric.docx`](docs/HCI%20Project%20(Phase%20II)%20rubric.docx)): project name *Maestro*, the GitHub and Trello links, and everyone's IDs. |

## How to run

You need Node 18+ and Python 3.10–3.12. Start order doesn't matter: every module reconnects every 2 s. On Windows, `setup.bat` does the one-time setup and `start-maestro.bat` does all of this and `stop-maestro.bat` stops it. By hand, one terminal per line, all from the repo root:

```
# once (or double-click setup.bat)
python -m venv .venv && .venv\Scripts\activate && pip install -r requirements.txt
cd ui && npm install && cd ..

python server/server.py                    # 1. socket server (Ahmed)
python context/context_module.py           # 2. context module (Marwan)
python gesture/gesture_module.py           # 3. gesture module (Mazen); --no-socket to try it alone
python bluetooth/bluetooth_module.py       # 4. Bluetooth module (Adel); --scanner mock without Bluetooth
python ui/bridge/ui_bridge.py              # 5. UI bridge (Hana)
cd ui && npm run dev                       # 6. web app: http://localhost:5173
```

**Offline tests (no camera, phones or network needed).** All of these passed on 3 Nov 2026.

| Module | Command | Result |
|---|---|---|
| Server | `python server/test_server.py` | 9 tests OK |
| Context | `python context/test_context.py` | 29 tests OK |
| Bluetooth | `python bluetooth/test_presence.py` | 16 tests OK |
| **Everything (Phase IV)** | `pytest` (repo root) | **228 passed** (15 Dec 2026) |
| Hand poses | `python gesture/test_hand_poses.py` | 15 tests OK |
| Air gestures | `python gesture/test_recognizer.py` | 10 tests OK |
| Camera preview stream | `python gesture/test_video_stream.py` | 4 tests OK |

**Testing without any modules.** The app runs on its own. The **Dev Simulator** panel (dev builds only) sends the same messages the modules send. Its keys:

| Key | Sends |
|---|---|
| Arrows | Move / skip / volume |
| Enter | 👍 |
| Space | ✋ |
| Backspace | ✊ |
| Delete | 👎 |
| M | Mode switch |
| P | Presence on/off |
| 1–5 | A phone arrives or leaves |

**See every screen.** http://localhost:5173/gallery shows all 36 screens and states, live.

**Demo machine.** Start Chrome with `--kiosk --autoplay-policy=no-user-gesture-required`, so the feedback sounds play without a click.
