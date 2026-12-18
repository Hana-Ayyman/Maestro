# Maestro: Vuforia AR on two surfaces, and a live gaze heat layer

**Date:** 18 Dec 2026 · **Status:** approved in chat, 18 Dec 2026 · **Source:** comments received on the project (relayed in chat, 18 Dec 2026).

## 1. Intent

The project comments asked for three things:

1. **Vuforia Engine** must be part of the project.
2. **AR objects must sit on surfaces, and there must be two of them.** Today one vinyl record hovers above a cup or the hand at a fixed tilt, which reads as "floating randomly". The comment wants an object that appears when a surface is shown to the camera and looks attached to it (for example resting on an open hand), and a second, different object for a second, different surface.
3. **A live gaze heatmap.** While the user looks at the app, the places they look at more are highlighted more. Today the heatmap is only a report page (`/heatmap`); live, the app shows a dot.

Why: these are grader comments on rubric items 3 (*Display AR object*, 2 pts) and 8 (*Gaze tracking heatmap & adaptive interface*, 2 pts).

## 2. Goals, non-goals, anti-goals

**Goals**
- Two printed cards are the two surfaces. Showing card 1 puts a vinyl record on it; card 2 puts a speaker on it; both cards in view show both objects at once.
- Each object is locked to its card: it moves, tilts and scales with the card, including when the card is held flat on a palm.
- The record spins and the speaker pulses only while Maestro is playing music; the record's label shows the current song.
- Everything runs at the same time on one laptop with its one webcam: gestures, gaze, face, emotion, YOLO and the Vuforia scene.
- In the web app, a heat layer over the live interface that builds up where the user looks and fades when they look away.

**Non-goals**
- Showing the Vuforia picture inside the web app's tracking card. It is shown in the Unity window.
- A phone build of the Unity scene.
- Tracking a bare hand with Vuforia (Vuforia tracks images and objects, not hands). "On my hand" is done with a card held in the hand.
- Changing or removing the code of the existing Python record (`vision/ar/vinyl.py`). It is turned **off at the demo**: `start-maestro.bat` passes `--no-ar`, so the Vuforia scene is the only AR shown (decided by the user, 18 Dec 2026).
- New socket message types.

**Anti-goals (a failure even if it runs)**
- Turning Vuforia on costs the demo its gestures or gaze (the camera conflict).
- The live heat layer covers the interface so much that it cannot be used, or changes experiment results because it is on by default.
- Teammates without OBS or Unity can no longer start Maestro.

## 3. Constraints

- Vuforia has no Python or browser SDK. It runs in Unity. On a desktop its webcam support works only in the Unity editor's Play Mode, so the scene is demoed from the open editor.
- Windows gives the webcam to one program. `gesture/gesture_module.py` owns it (RUBRIC-PHASE4 shared constants).
- Unity is not installed on the dev PC. The Unity scene cannot be run or tested by the agent; the team runs it. Installing Unity, the Vuforia package and the license key are manual steps for a person.
- Stack and rules of the Phase IV design stay: the UI acts only on `load_content`; gaze points are feedback only.
- The UI has no test runner; UI changes are checked with `npm run build` and in the browser (the Dev Simulator can generate gaze points).

## 4. Approaches considered

**Where Vuforia gets its camera picture**

| Approach | Trade-off | Verdict |
|---|---|---|
| **A. Maestro feeds a virtual camera.** The gesture module keeps the real webcam and also publishes each raw frame to a virtual camera (`pyvirtualcam`, using the driver installed by OBS Studio). Vuforia's Play Mode is set to read that device. | One laptop, one webcam, everything runs together. Needs OBS Studio installed once. Not yet tested with Vuforia on this machine. | **Chosen** (the user's idea, confirmed in chat) |
| B. Unity scene on an Android phone | No camera conflict and a normal installed app, but needs a phone, the Android build tools, and the AR is on a different device from Maestro. | Rejected: more setup |
| C. Windows 11 multi-app camera setting | No extra software, but depends on both OpenCV's and Unity's capture accepting a shared camera. | **Fallback 1** if A fails |
| D. Take turns: stop the gesture module while Unity runs | Always works, but no gestures or gaze while AR is shown. | **Fallback 2** |
| E. A second USB webcam | Works, costs hardware. | Rejected |

**Live heat layer:** one sensible way. Reuse `ui/src/lib/heatmap.ts` on a canvas over the stage. A separate window or drawing it in the Python preview would not put the heat on the interface the user is looking at.

## 5. Design

### 5.1 Virtual camera (Python, `gesture/`)

- A small `VirtualCam` wrapper next to `FrameStream` in `gesture/video_stream.py`. It opens `pyvirtualcam.Camera` lazily on the first frame (size from the frame, 30 fps, BGR) and sends every raw camera frame from the camera thread (`on_frame` in `gesture_module.py`).
- Frames are **raw**: not mirrored and with nothing drawn on them, so Vuforia sees the cards as printed.
- New flag `--no-virtual-cam`, like the other `--no-*` flags. On by default.
- Soft failure: if `pyvirtualcam` is not installed or there is no virtual camera driver (no OBS), print one line saying how to turn it on and carry on without it. Maestro must start exactly as before.
- `pyvirtualcam` is added to `requirements.txt`.

### 5.2 Play state for Unity (Python, `gesture/`)

- The preview server (`FrameStream`, `http://127.0.0.1:8766`) gets one more path, `GET /state`, returning JSON: `{"playing": bool, "title": str, "artist": str}`.
- The values come from the `ui_state` messages the gesture process already receives. The track is captured in `gesture_module.py`'s `on_message`, not read from `ArStage`, so `/state` works with `--no-ar` too. No server or message-format change. With nothing playing: `playing` false and empty strings.
- Chosen over a socket client in Unity because it needs no new module name in the server's routes and Unity can poll it with a plain web request.

### 5.3 Unity scene (`unity/MaestroAR/`)

The repo holds a minimal Unity project folder that Unity can open directly ("Add project from disk"); Unity generates the rest. A `.gitignore` there keeps `Library/`, `Temp/`, `Logs/`, `UserSettings/`, `Obj/` and build output out of git.

- `Assets/Maestro/MaestroAR.cs`: one script, attached to an empty GameObject. At start it:
  - creates the two image targets **at runtime** from the two card pictures (Vuforia's runtime image-target creation from a texture, with the printed width in metres), so no Vuforia Target Manager upload is needed;
  - builds the two objects from Unity primitives, as children of their targets, so no model files are needed:
    - **record** (card 1): a thin black disc, groove rings, a purple label (`#7C5CFF`) with the song title and artist as text, lying flat on the card;
    - **speaker** (card 2): a box standing on the card with a round cone on its front;
  - polls `/state` about twice a second: while `playing`, the record spins at 33⅓ rpm and the speaker's cone pulses; otherwise both are still. If `/state` cannot be reached, both stay still and the label reads "Maestro".
- Objects are shown only while their card is tracked (Vuforia's default behaviour for target children). Two targets can be tracked at once (Vuforia setting "max simultaneous tracked images" = 2).
- `Assets/StreamingAssets/Cards/card-record.png` and `card-speaker.png` (loaded from disk at runtime, so no Unity import settings are needed): the two card pictures, also used for printing. They are generated by a small script (`unity/make_cards.py`, OpenCV) as dense, high-contrast, non-repeating patterns with a clear title on each, because Vuforia needs many distinct corners to track well. Printed width: 12 cm.
- `unity/README.md`: click-by-click steps for a person:
  1. Install OBS Studio (once, for the virtual camera driver).
  2. Install Unity Hub and a Unity LTS editor that the current Vuforia Engine supports.
  3. Add `unity/MaestroAR` in Unity Hub and open it.
  4. Add the Vuforia Engine package; create a free Vuforia developer account and paste a Basic license key into Vuforia Configuration.
  5. In a new scene: delete Main Camera, add *Vuforia Engine → AR Camera*, add an empty GameObject with `MaestroAR`.
  6. Vuforia Configuration → Play Mode → camera device: the OBS virtual camera.
  7. Print the two cards. Start Maestro (`start-maestro.bat`), then press Play in Unity.
  8. What to do if the virtual camera does not show up (fallbacks C and D).
  9. Demo notes:
     - **Holding a card:** the gesture module still sees the hand under a card, and an open palm means play / pause. Rest the card on the palm so it covers it, or hold it by the edge, if playback toggles.
     - **Two windows:** the web app stays maximised (gaze is calibrated to it). Switch to the Unity window with Alt-Tab, or put Unity on a second monitor if there is one. Turn on Unity's *Run In Background* player setting so the scene keeps running when it is not in front.
     - **Tracking range:** the camera's resolution is not changed for Vuforia. If a card is lost at arm's length, hold it closer or print it larger.

### 5.4 Live gaze heat layer (UI)

- New component `ui/src/components/GazeHeat.tsx`, mounted in `AppShell` beside `GazeDot`: a 1440 × 900 canvas over the stage, `pointer-events: none`. It is drawn above the screens and the overlays (Help, Add to playlist: their samples are stored under their own screen names, so they get their own heat) and below the gaze dot and toasts. It never takes input.
- About four times a second it draws the gaze samples of the **current screen** from the **last 30 s** (`useGaze().samples`) with the existing `renderHeatmap`.
- "More looking, more highlight": `renderHeatmap` gets an optional fixed full-scale value. The live layer uses a fixed scale (full red at about 3 s of looking at one spot, 45 samples at 15 Hz) instead of normalising to the hottest spot, so a glance is faint blue and a long look turns red. `/heatmap` keeps its current normalised behaviour.
- Heat fades because samples older than 30 s drop out; changing screen starts clean because only the current screen's samples are drawn.
- A `heat` flag in `store/gaze.ts`, **off by default**, with a "Live heat" toggle in the sidebar that works with gestures like the other sidebar items. The layer is drawn at about 60 % opacity so the interface stays readable.
- While an experiment run is active (`store/experiment.ts`), the layer is not drawn, whatever the toggle says, so it cannot affect results.

### 5.5 Docs

- `RUBRIC-PHASE4.md` rows 3 and 8, `README.md` and `TASKS.md` get the new parts and the manual steps (install OBS and Unity, license key, print cards, live check).

## 6. Order of work and checks

1. **Everything is built first, then handed over.** The agent cannot run Unity, so the build does not wait for the feasibility check. The first thing the team does after installing OBS and Unity (about 10 min): Maestro running with the virtual camera on; in Unity, confirm the OBS virtual camera can be chosen and shows the picture in Play Mode. If not, switch to fallback C, then D. Nothing is removed in that case: the virtual camera code stays (it is harmless when unused) and the Unity scene, `/state` and the heat layer do not change.
2. Virtual camera and `/state`: unit tests in `gesture/test_video_stream.py` (`/state` JSON; a missing driver does not raise; frames are sent unmirrored with a fake camera object). `pytest` stays green.
3. Cards and Unity script: `make_cards.py` runs and writes both pictures. The C# script is reviewed by reading; it is run by the team in Unity.
4. Heat layer: `npm run build` passes; in the browser, the Dev Simulator's "Scan the screen" shows heat building and fading with the toggle on, and nothing with it off.

## 7. Left to the builder

- Exact look of the two objects and the card patterns.
- Exact Vuforia API names for runtime image targets and the supported Unity version: check Vuforia's current documentation, do not rely on memory.
- Where exactly the toggle sits in the sidebar and its wording.
- The fixed heat scale and the 30 s window may be tuned after seeing them live.

## 8. Calls made by the agent (not decided by the user)

- Play state reaches Unity through `GET /state` on the preview server, not through the socket server.
- Image targets are created at runtime from the card pictures, not through the Vuforia Target Manager.
- Objects are built from primitives in code, not imported models.
- The virtual camera is on by default and fails softly.
- The existing Python record's code stays unchanged.
- Heat layer: 30 s window, fixed scale, off by default, sidebar toggle, hidden during experiment runs, drawn above overlays.
- Build everything before the Unity feasibility check; keep the virtual camera code even if a fallback is used.
- Cards on a palm may trigger play / pause: handled by a demo note, not by code.
- Camera resolution is not changed for Vuforia.