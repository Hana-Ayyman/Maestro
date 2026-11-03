# Maestro: Phase II tasks

Phase II rubric: 8 items, 10 points.

## Done

| Owner | Work | Rubric item | Where |
|---|---|---|---|
| Hana | **The app**: all 8 Phase 1 screens and 22 global states, built from Hana's mockups. Gesture navigation, both gesture modes, and context-based content. | Implementation of Figma Interface | [`ui/`](ui/) (mockups in [`ui/design/`](ui/design/)) |
| Hana | **UI bridge**, so the browser app can talk to the team's TCP server | Socket Programming (UI side) | [`ui/bridge/`](ui/bridge/) |
| Hana | **Scenario**: "Cooking dinner with Maestro", Phase II version, plus the Karim variant | Scenario | [`docs/scenario.md`](docs/scenario.md) |
| Hana | **Context rules proposal** (agreement #3, with Marwan) | Load Different Content based on Context | [`docs/context-rules.md`](docs/context-rules.md) |
| Adel | **Bluetooth module**: finds registered phones, captures the user ID, and sends `user_discovered` / `user_lost`. 16 offline tests pass. | Use Bluetooth to Capture UserID and discover | [`bluetooth_module/`](bluetooth_module/) |
| Adel | **Survey & Critical Analysis**: comparison with existing products, critique and 15 references, plus the script that analyses the survey answers | Survey & Critical Analysis | [`docs/survey-critical-analysis.md`](docs/survey-critical-analysis.md), [`docs/survey/analyze_survey.py`](docs/survey/analyze_survey.py) |
| Mazen | **Gesture module** (was task 4): MediaPipe Hands (8 hand poses) and MediaPipe Pose + DollarPy (7 arm gestures), two modes switched with 🤟, plus `presence_changed`. 11 + 7 offline tests pass. | Track Skeleton + DollarPy | [`Phase2_Mazen_MediaPipe/gesture_module/`](Phase2_Mazen_MediaPipe/gesture_module/), [`gestures.md`](Phase2_Mazen_MediaPipe/gestures.md), [`DECISIONS-Mazen.md`](Phase2_Mazen_MediaPipe/DECISIONS-Mazen.md) |
| Mazen | **Message format** (agreement #2): the JSON schema with an example of each message | Socket Programming | [`Phase2_Mazen_MediaPipe/message-format.json`](Phase2_Mazen_MediaPipe/message-format.json) |
| Ahmed | **Socket server**: TCP `127.0.0.1:65434`, validates and routes by type, attaches the Bluetooth user to each gesture, replays state to late joiners, and stands in for the context module until it connects. 8 offline tests pass. | Socket Programming | [`Server - Ahmed/`](Server%20-%20Ahmed/) |
| Mazen | **README for Phase II** (was task 11): overview, architecture, team and repository map | none | [`README.md`](README.md) |
| Mazen | **Message format update** (§6 of context-rules): added `ui_state` message type, new `load_content.action` values (`focus_up/down/left/right`, `select`, `pause`, `resume`), and `victory` gesture | Socket Programming | [`Phase2_Mazen_MediaPipe/message-format.json`](Phase2_Mazen_MediaPipe/message-format.json) |
| Ahmed + Mazen | **`ui_state` routing in the server**: the server now accepts `ui_state` from the UI and forwards it to the context module. 9 tests pass. | Socket Programming | [`Server - Ahmed/server.py`](Server%20-%20Ahmed/server.py) |
| Marwan | **Context module**: handles gesture, Bluetooth, presence and UI-state messages using the agreed context rules; includes 29 offline tests. | Load Different Content based on Context | [`context_module.py`](context_module.py), [`test_context.py`](test_context.py), [`fake_server.py`](fake_server.py) |
| Marwan | **Phase II PACT analysis**: documents how Phase II changes people, activities, context, and technology. | PACT Analysis (1 pt) | [`docs/pact-analysis-phase2.md`](docs/pact-analysis-phase2.md) |

## To do

| # | Task | Owner | Rubric item | Details |
|---|---|---|---|---|
| 1 | **Survey results** | Adel | Survey & Critical Analysis | Export the Google Form answers (.csv), run `python docs/survey/analyze_survey.py responses.csv -o docs/survey/results.md`, then write the key findings in §2 of the survey document. |
| 2 | **Confirm or change the context rules** | Marwan (with Hana) | Load Different Content (2 pts) | Review [`docs/context-rules.md`](docs/context-rules.md) (rules R1–R9 and the gestures-by-screen table) with Hana; update the module if any changes are agreed. |
| 3 | **Test Bluetooth with real phones** | Adel | Use Bluetooth | Use a laptop with Bluetooth, or a USB Bluetooth dongle. Follow the five demo steps in [`bluetooth_module/DESIGN.md` §7](bluetooth_module/DESIGN.md). |
| 4 | **Set up your phone for sign-in** | Everyone | Use Bluetooth | Install **nRF Connect**. In its Advertiser tab, advertise your name: **U1 Adel, U2 Hana, U3 Mazen, U4 Marwan, U5 Ahmed**, e.g. `MAESTRO-U2`. Keep the app open during the demo. |
| 5 | **Full integration test** | Ahmed (leads), everyone | All technical items | Run every module together (see "How to run") and act out the scenario steps 1–15 in [`docs/scenario.md`](docs/scenario.md). |
| 6 | **Prepare the submission** | Everyone | All | Put the Scenario, PACT and Survey into the Phase II report. Fill in the rubric sheet ([`docs/HCI Project (Phase II) rubric.docx`](docs/HCI%20Project%20(Phase%20II)%20rubric.docx)): project name *Maestro*, the GitHub and Trello links, and everyone's IDs. |

## How to run

You need Node 18+ and Python 3.10–3.12. Start order doesn't matter: every module reconnects every 2 s.

```
# 1. Server (Ahmed), or Mazen's mock_server.py for testing
python "Server - Ahmed/server.py"          # add --no-fallback once the context module runs

# 2. Gesture module (Mazen); add --no-socket to try it alone
cd Phase2_Mazen_MediaPipe/gesture_module && pip install -r requirements.txt && python gesture_module.py

# 3. Bluetooth module (Adel); add --scanner mock to test without Bluetooth
cd bluetooth_module && pip install -r requirements.txt && python bluetooth_module.py

# 4. Context module (Marwan)
python context_module.py

# 5. UI bridge + app (Hana)
pip install -r ui/bridge/requirements.txt && python ui/bridge/ui_bridge.py
cd ui && npm install && npm run dev        # http://localhost:5173
```

**Offline tests (no camera, phones or network needed).** All of these passed on 3 Nov 2026.

| Module | Command | Result |
|---|---|---|
| Server | `cd "Server - Ahmed" && python test_server.py` | 9 tests OK |
| Context | `python -m unittest test_context -v` | 29 tests OK |
| Bluetooth | `cd bluetooth_module && python test_presence.py` | 16 tests OK |
| Hand poses | `cd Phase2_Mazen_MediaPipe/gesture_module && python test_hand_poses.py` | 11 tests OK |
| Arm gestures | `cd Phase2_Mazen_MediaPipe/gesture_module && python test_recognizer.py` | 7 tests OK |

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
