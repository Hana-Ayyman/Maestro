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
| Ahmed | **Socket server** (most of task 6): TCP `127.0.0.1:65434`, validates and routes by type, attaches the Bluetooth user to each gesture, replays mode, presence and users to late joiners, and stands in for the context module until it connects. 8 offline tests pass. | Socket Programming | [`Server - Ahmed/`](Server%20-%20Ahmed/) |
| Mazen | **README for Phase II** (was task 11): overview, architecture, team and repository map | none | [`README.md`](README.md) |

## To do

| # | Task | Owner | Rubric item | Details |
|---|---|---|---|---|
| 1 | **Confirm or change the context rules** | Marwan (with Hana) | Load Different Content (2 pts) | Read [`docs/context-rules.md`](docs/context-rules.md) (rules R1–R9 and the gestures-by-screen table) and tell Hana what to change. This blocks task 2. |
| 2 | **Build the context module** | Marwan | Load Different Content (2 pts) | Apply the confirmed rules: receive gestures, Bluetooth, presence and `ui_state`, and send `load_content`. Until it's ready, the app's built-in copy of the rules lets us demo. |
| 3 | **Update the PACT analysis for Phase II** | Marwan | PACT Analysis | Phase 1 §3.2–3.6 still holds. What changed: users are identified by their phone (Bluetooth); the highlight replaces the hand cursor; presence and time of day replace the objects; there are two gesture modes; the technology is now MediaPipe Hands/Pose, DollarPy, Bluetooth and a socket server, with no object detection and no voice. |
| 5 | **Add the requested message parts** to `message-format.json` | Mazen | Socket Programming | New `load_content.action` values: `focus_up`, `focus_down`, `focus_left`, `focus_right`, `select`, `pause`, `resume`. New message type `ui_state` `{screen, user_id, playing, undo_open}`. Optional: a `victory` hand pose for "Add to playlist". The app already uses these. Details: [`docs/context-rules.md` §6](docs/context-rules.md). |
| 6 | **Finish the server routing for the UI** | Ahmed | Socket Programming | The server is done except for the UI routing in [`docs/context-rules.md` §6](docs/context-rules.md):<br>**a.** Accept `ui_state` from the UI and pass it to the context module. Today it is dropped as an "unknown type".<br>**b.** Also forward `gesture_detected` and `presence_changed` to the UI. The tracking card and the app's built-in context rules need them. `test_full_chain` currently checks that the UI does *not* get gestures, so update it too.<br>**c.** The fallback always sends `screen: "now_playing"`. Once the app gets a real `load_content`, it turns off its own rules, so every gesture would jump to Now Playing, even on browse screens. Suggestion: once **b** is done, skip the fallback whenever the UI is connected, and let the app's built-in rules handle it until Marwan's module is ready. |
| 7 | **Survey results** | Adel | Survey & Critical Analysis | Export the Google Form answers (Responses → Download .csv), run `python docs/survey/analyze_survey.py responses.csv -o docs/survey/results.md`, then write the key findings in §2 of the survey document. |
| 8 | **Test Bluetooth with real phones** | Adel | Use Bluetooth | Use a laptop with Bluetooth, or a USB Bluetooth dongle. Follow the five demo steps in [`bluetooth_module/DESIGN.md` §7](bluetooth_module/DESIGN.md). |
| 9 | **Set up your phone for sign-in** | Everyone | Use Bluetooth | Install **nRF Connect**. In its Advertiser tab, advertise your name: **U1 Adel, U2 Hana, U3 Mazen, U4 Marwan, U5 Ahmed**, e.g. `MAESTRO-U2`. Keep the app open during the demo. |
| 10 | **Full integration test** | Ahmed (leads), everyone | All technical items | Run every module together (see "How to run") and act out the scenario steps 1–15 in [`docs/scenario.md`](docs/scenario.md). |
| 12 | **Prepare the submission** | Everyone | All | Put the Scenario, PACT and Survey into the Phase II report. Fill in the rubric sheet: project name *Maestro*, the GitHub and Trello links, and everyone's IDs. |
| 13 | **Stop tracking `__pycache__`** | Mazen | none | The `.pyc` files in `Phase2_Mazen_MediaPipe/gesture_module/__pycache__/` were committed even though `.gitignore` excludes them, and running the tests modifies them. Run `git rm -r --cached Phase2_Mazen_MediaPipe/gesture_module/__pycache__`. |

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

# 5. UI bridge + app (Hana)
pip install -r ui/bridge/requirements.txt && python ui/bridge/ui_bridge.py
cd ui && npm install && npm run dev        # http://localhost:5173
```

**Offline tests (no camera, phones or network needed).** All of these passed on 3 Nov 2026.

| Module | Command | Result |
|---|---|---|
| Server | `cd "Server - Ahmed" && python test_server.py` | 8 tests OK |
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
