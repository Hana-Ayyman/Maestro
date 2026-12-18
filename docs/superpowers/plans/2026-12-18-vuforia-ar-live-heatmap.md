# Vuforia AR on Two Surfaces + Live Gaze Heat Layer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a Unity + Vuforia scene that puts a record and a speaker on two printed cards, fed by Maestro's webcam through a virtual camera, and a live gaze heat layer in the web app.

**Architecture:** The gesture module keeps the webcam and additionally (a) sends every raw frame to a virtual camera and (b) serves the play state as `GET /state` on its preview server. A minimal Unity project in `unity/MaestroAR/` reads the virtual camera through Vuforia, creates two image targets at runtime from two card pictures, and polls `/state`. In the web app a canvas over the stage draws the last 30 s of gaze on the current screen.

**Tech Stack:** Python 3.12, OpenCV, `pyvirtualcam` (OBS virtual camera driver); Unity LTS + Vuforia Engine (C#); React 18 + TypeScript + Zustand.

**Spec:** `docs/superpowers/specs/2026-12-18-vuforia-ar-live-heatmap-design.md`

## Global Constraints

- Maestro must start exactly as before when `pyvirtualcam`, OBS or Unity are missing: one log line, no exception.
- Frames sent to the virtual camera are raw: not mirrored, nothing drawn on them.
- No new socket message types; no change to `server/` or `docs/message-format.json`.
- The UI acts only on `load_content`; gaze stays feedback only.
- The heat layer is off by default and never drawn while an experiment is active (`useExperiment().phase !== 'off'`).
- `vision/ar/vinyl.py` is not edited. `start-maestro.bat` passes `--no-ar`.
- The Unity scene cannot be run by the agent. Do not claim it works; say it is unrun. Check Vuforia API names and the supported Unity version against Vuforia's current documentation, not memory.
- Record label colour `#7C5CFF`; record speed 33⅓ rpm; printed card width 0.12 m.
- Work on a branch off `main` (`vuforia-ar-live-heat`). Commit only when the user has said to.
- Existing style: Python docstring at the top of each file saying what it is for; UI components with a short header comment.

## Review Focus

1. **OBS or `pyvirtualcam` missing** → Maestro starts, one line printed, never retried per frame. (Task 1 test)
2. **Virtual camera fails mid-run** (device taken away, frame size changes) → sending stops quietly; the camera thread and the preview keep running. (Task 1 test)
3. **`/state` asked before any `ui_state`, or with no track, or a title with quotes / non-ASCII** → valid JSON, `playing` false and empty strings when there is no track. (Task 1 test)
4. **Unity pressed Play while Maestro is not running, or Maestro stops** → objects stay still, label reads "Maestro", no error spam every poll. (Task 3, by reading: no test possible here)
5. **Heat toggle left on, then an experiment starts or the screen changes** → nothing drawn during the experiment; a new screen starts with no heat from the old one. (Task 4 browser check)

---

### Task 1: Virtual camera and `/state` in the gesture module

**Files:**
- Modify: `gesture/video_stream.py` (add `VirtualCam`; `/state` and `set_track` on `FrameStream`)
- Modify: `gesture/gesture_module.py` (flag, wiring in `main()` around lines 176–229)
- Modify: `gesture/test_video_stream.py`
- Modify: `requirements.txt`, `start-maestro.bat:22`

**Interfaces:**
- Produces: `GET http://127.0.0.1:8766/state` → `200`, `Content-Type: application/json`, body `{"playing": bool, "title": str, "artist": str}`. Task 3's Unity script polls this.
- Produces: `FrameStream.set_track(track: dict | None) -> None`; `VirtualCam(fps=30, factory=None, log=print)` with `send(frame) -> None` and `close() -> None`.

- [ ] **Step 1: Write the failing tests** in `gesture/test_video_stream.py` (same `unittest` style; import `VirtualCam`, `json`)

```python
class StateTest(unittest.TestCase):
    def get_state(self, stream):
        with socket.create_connection(stream.address, timeout=3) as s:
            s.sendall(b"GET /state HTTP/1.1\r\nHost: x\r\n\r\n")
            data = b""
            while True:
                chunk = s.recv(65536)
                if not chunk:
                    break
                data += chunk
        head, body = data.split(b"\r\n\r\n", 1)
        self.assertIn(b"application/json", head)
        return json.loads(body.decode("utf-8"))

    def test_state_without_track(self):
        stream = FrameStream(port=free_port()).start()
        try:
            self.assertEqual(self.get_state(stream), {"playing": False, "title": "", "artist": ""})
            stream.set_track(None)
            self.assertEqual(self.get_state(stream), {"playing": False, "title": "", "artist": ""})
        finally:
            stream.close()

    def test_state_with_track(self):
        stream = FrameStream(port=free_port()).start()
        try:
            stream.set_track({"title": 'Snow "Drift" é', "artist": "Maestro", "playing": True, "id": "s4"})
            self.assertEqual(self.get_state(stream), {"playing": True, "title": 'Snow "Drift" é', "artist": "Maestro"})
        finally:
            stream.close()


class FakeVirtualCamera:
    def __init__(self, fail_after=None):
        self.frames, self.fail_after, self.closed = [], fail_after, False

    def send(self, frame):
        if self.fail_after is not None and len(self.frames) >= self.fail_after:
            raise RuntimeError("device gone")
        self.frames.append(frame)

    def close(self):
        self.closed = True


class VirtualCamTest(unittest.TestCase):
    def test_sends_raw_frames_at_the_frame_size(self):
        made, fake = [], FakeVirtualCamera()
        cam = VirtualCam(factory=lambda w, h, fps: made.append((w, h, fps)) or fake, log=lambda m: None)
        frame = np.zeros((480, 640, 3), np.uint8)
        frame[:, :10] = 255                                   # left edge marked: must stay on the left
        cam.send(frame)
        cam.send(frame)
        self.assertEqual(made, [(640, 480, 30)])              # opened once, lazily
        self.assertEqual(len(fake.frames), 2)
        self.assertEqual(int(fake.frames[0][0, 0, 0]), 255)   # not mirrored
        cam.close()
        self.assertTrue(fake.closed)

    def test_missing_driver_logs_once_and_never_raises(self):
        calls, lines = [], []

        def factory(w, h, fps):
            calls.append(1)
            raise RuntimeError("no virtual camera driver")

        cam = VirtualCam(factory=factory, log=lines.append)
        for _ in range(3):
            cam.send(np.zeros((4, 4, 3), np.uint8))
        self.assertEqual(len(calls), 1)                       # not retried on every frame
        self.assertEqual(len(lines), 1)
        cam.close()

    def test_failure_while_sending_turns_it_off(self):
        fake, lines = FakeVirtualCamera(fail_after=1), []
        cam = VirtualCam(factory=lambda w, h, fps: fake, log=lines.append)
        for _ in range(3):
            cam.send(np.zeros((4, 4, 3), np.uint8))
        self.assertEqual(len(fake.frames), 1)
        self.assertEqual(len(lines), 1)

    def test_changed_frame_size_turns_it_off(self):
        fake = FakeVirtualCamera()
        cam = VirtualCam(factory=lambda w, h, fps: fake, log=lambda m: None)
        cam.send(np.zeros((4, 4, 3), np.uint8))
        cam.send(np.zeros((8, 8, 3), np.uint8))
        self.assertEqual(len(fake.frames), 1)
```

- [ ] **Step 2: Run to verify they fail**

Run: `.venv\Scripts\python -m pytest gesture/test_video_stream.py -q`
Expected: collection error, `cannot import name 'VirtualCam'`.

- [ ] **Step 3: Implement in `gesture/video_stream.py`**

- `FrameStream.__init__`: `self.state = {"playing": False, "title": "", "artist": ""}`.
- `FrameStream.set_track(track)`: replace `self.state` with a new dict built from `track` (`bool(track.get("playing"))`, `str(track.get("title") or "")`, `str(track.get("artist") or "")`), or the empty state for `None`.
- `do_GET`: path `/state` → 200, `Content-Type: application/json`, `Cache-Control: no-store`, `Content-Length`, body `json.dumps(stream.state).encode("utf-8")`.
- `class VirtualCam`: opens on the first `send` with `factory(width, height, fps)`; the default factory imports `pyvirtualcam` inside the function and returns `pyvirtualcam.Camera(width=w, height=h, fps=fps, fmt=pyvirtualcam.PixelFormat.BGR)`. Any exception from the factory or from the device's `send`, or a frame whose size differs from the opened size, turns it off for good and logs exactly one line: `virtual camera OFF (<error>). For Vuforia: install OBS Studio and pip install pyvirtualcam (see unity/README.md)`. `close()` closes the device if open.
- Update the module docstring: it now also feeds the virtual camera and serves `/state`.

- [ ] **Step 4: Run to verify they pass**

Run: `.venv\Scripts\python -m pytest gesture/test_video_stream.py -q`
Expected: 10 passed (4 existing + 6 new).

- [ ] **Step 5: Wire into `gesture/gesture_module.py`**

- `parse_args`: `--no-virtual-cam`, help `do not feed the virtual camera (used by the Unity / Vuforia scene)`.
- `main()`: create `stream = FrameStream(...)` **before** `MaestroClient(...).start()` (today the client starts first; `on_message` will now use `stream`). In `on_message`, for `type == "ui_state"`: `stream.set_track(data.get("track"))`. This is independent of `vision` / `ArStage`, so it works with `--no-ar`.
- `vcam = None if args.no_virtual_cam or args.video else VirtualCam()`; in `on_frame(raw)`, first line: `if vcam: vcam.send(raw)` (before the mirrored preview is drawn; `raw` must not be modified). Close it in the `finally` that stops the camera.
- `--video` runs do not feed the virtual camera (test clips are not a camera).

- [ ] **Step 6: `requirements.txt` and `start-maestro.bat`**

- `requirements.txt`, under the `gesture/` block: a comment line `# feeds the webcam to the Unity / Vuforia scene (unity/README.md); needs the OBS Studio virtual camera driver` then `pyvirtualcam>=0.11`.
- `start-maestro.bat:22`: `gesture\gesture_module.py --no-ar`.

- [ ] **Step 7: Verify the whole suite and a start without OBS**

Run: `.venv\Scripts\python -m pytest -q`
Expected: all pass (228 before + 6).
Run: `.venv\Scripts\python gesture/gesture_module.py --no-socket --video <any clip or a missing camera>` for a few seconds: the module starts; no traceback from the virtual camera.

- [ ] **Step 8: Commit** `gesture/`, `requirements.txt`, `start-maestro.bat`: `Gesture module: virtual camera feed and /state for the Vuforia scene`

---

### Task 2: The two card pictures

**Files:**
- Create: `unity/make_cards.py`
- Create (generated, committed): `unity/MaestroAR/Assets/StreamingAssets/Cards/card-record.png`, `card-speaker.png`

**Interfaces:**
- Produces: two PNGs, 1200 × 1200 px, RGB, file names exactly as above. Task 3 loads them by these names.

- [ ] **Step 1: Write `unity/make_cards.py`**

`make_card(title: str, seed: int, size: int = 1200) -> np.ndarray` and a `__main__` that writes both files (seeds 1 and 2, titles `MAESTRO RECORD` and `MAESTRO SPEAKER`). The picture must suit Vuforia image tracking: many sharp corners, high contrast, no repeating pattern, no large blank or symmetric areas. Use a white background filled with a few hundred random dark and coloured polygons and rectangles of mixed sizes (seeded `np.random.default_rng`), the title in a bold band across the middle, and a thin white margin. The two cards must look clearly different from each other (different seeds and a different dominant colour).

- [ ] **Step 2: Run it and check the output**

Run: `.venv\Scripts\python unity/make_cards.py`
Expected: both files exist. Then check with OpenCV in a one-off command: each is 1200 × 1200, and `cv2.goodFeaturesToTrack` (grey, `maxCorners=2000`, `qualityLevel=0.01`, `minDistance=8`) finds more than 500 corners on each. Open both images and look at them.

- [ ] **Step 3: Commit** `Unity: generated Vuforia image-target cards`

---

### Task 3: Unity project, script and setup guide

**Files:**
- Create: `unity/MaestroAR/Assets/Maestro/MaestroAR.cs`
- Create: `unity/MaestroAR/.gitignore` (`/Library/`, `/Temp/`, `/Logs/`, `/UserSettings/`, `/Obj/`, `/Build/`, `/Builds/`, `*.csproj`, `*.sln`)
- Create: `unity/README.md`

**Interfaces:**
- Consumes: `GET http://127.0.0.1:8766/state` (Task 1); `StreamingAssets/Cards/card-record.png`, `card-speaker.png` (Task 2).

- [ ] **Step 1: Check the current Vuforia documentation** (web) for: the runtime image-target call (`VuforiaBehaviour.Instance.ObserverFactory.CreateImageTarget(Texture2D, float widthMetres, string name)` in recent versions), the requirement that the texture be readable and its accepted formats, the started callback (`VuforiaApplication.Instance.OnVuforiaStarted`), the component that shows / hides a target's children (`DefaultObserverEventHandler`), how to choose the Play Mode camera device, the "max simultaneous tracked images" setting, how the package is added, and which Unity LTS versions are supported. Use what the documentation says; record the Vuforia and Unity versions in the README.

- [ ] **Step 2: Write `MaestroAR.cs`** — one `MonoBehaviour`, public fields `stateUrl = "http://127.0.0.1:8766/state"`, `cardWidthMetres = 0.12f`.

- When Vuforia has started: load each card PNG from `Application.streamingAssetsPath + "/Cards/…"` with `File.ReadAllBytes` + `Texture2D.LoadImage` (gives a readable texture, no import settings needed), create the two image targets, add the show / hide handler to each.
- Build the objects from primitives as children of their target, sized relative to `cardWidthMetres`, origin on the card's surface:
  - **record** on `card-record`: a flat black cylinder (diameter ≈ the card width), a few thin dark-grey groove rings, a `#7C5CFF` label disc, a `TextMesh` with title and artist lying on the label (child of the spinning part so it turns), all flat on the card;
  - **speaker** on `card-speaker`: a dark box standing on the card (≈ 0.6 × card width wide, taller than wide) with a lighter cylinder "cone" on its front face.
- A coroutine polls `stateUrl` every 0.5 s with `UnityWebRequest` (timeout 1 s) and parses the three fields with `JsonUtility` into a small serializable class. On failure: `playing = false`, title `Maestro`, artist empty; log the failure once, and once more when it recovers, not every poll.
- `Update`: while `playing`, rotate the record about its own axis at `33.333f * 360f / 60f` degrees per second and scale the cone with a ~2 Hz pulse (±8 %); otherwise leave both still. Label text: the title and artist, or `Maestro` when the title is empty.
- Header comment: what the script is, that the camera picture comes from Maestro's virtual camera, and that it was written without being run in Unity.

- [ ] **Step 3: Write `unity/README.md`** — numbered, click-by-click, for a teammate who has never used Unity:

1. Install OBS Studio (only for its virtual camera driver; it does not need to be running). `pip install -r requirements.txt` again (adds `pyvirtualcam`).
2. Install Unity Hub and the Unity LTS version from Step 1.
3. Unity Hub → Add → project from disk → `unity/MaestroAR`.
4. Add the Vuforia Engine package (the way Step 1 found); create a free Vuforia developer account; create a Basic license key; paste it into Vuforia Configuration. The key is personal: do not commit it (say which file holds it and that it is git-ignored or must be left uncommitted, per what Step 1 found).
5. New scene: delete Main Camera; add *Vuforia Engine → AR Camera*; add an empty GameObject and attach `MaestroAR`; save the scene.
6. Vuforia Configuration: Play Mode camera device = the OBS virtual camera; max simultaneous tracked images = 2. Project Settings → Player → *Run In Background* on.
7. Print both cards from `Assets/StreamingAssets/Cards/` at 12 cm wide, on matte paper, flat.
8. **First check (10 min):** `start-maestro.bat`, then Play in Unity. The Game view must show the webcam picture. Show a card: its object appears on it.
9. If the virtual camera is not listed or the picture is black: (a) Windows Settings → Bluetooth & devices → Cameras → the webcam → allow multiple apps, then choose the real webcam in Vuforia; (b) otherwise close the "Maestro - gesture camera" window while showing the AR and choose the real webcam.
10. Demo notes from the spec §5.3 step 9: holding a card (open palm = play / pause), two windows (Alt-Tab or second monitor), tracking range (closer or larger card).
11. What the scene does: record on card 1, speaker on card 2, both move with the cards, spin / pulse while Maestro plays, label shows the song.

- [ ] **Step 4: Review by reading.** Re-read `MaestroAR.cs` against the Step 1 documentation line by line (API names, namespaces `Vuforia`, `UnityEngine.Networking`, coroutine disposal of the request, no per-frame allocations in `Update`). If a C# compiler is available (`dotnet`), do not try to compile against Unity; say in the hand-over that the script is unrun.

- [ ] **Step 5: Commit** `Unity: Vuforia scene script, project folder and setup guide`

---

### Task 4: Live gaze heat layer (UI)

**Files:**
- Modify: `ui/src/lib/heatmap.ts` (`renderHeatmap` gets a fourth optional parameter)
- Modify: `ui/src/store/gaze.ts` (`heat: boolean`, default `false`)
- Create: `ui/src/components/GazeHeat.tsx`
- Modify: `ui/src/components/AppShell.tsx` (mount `<GazeHeat />` just before `<GazeDot />`)
- Modify: `ui/src/components/Sidebar.tsx` (toggle item), `ui/src/styles/index.css` (`.gaze-heat`)

**Interfaces:**
- `renderHeatmap(canvas, points, radius = 40, fullScale?: number)`: with `fullScale`, colour is `min(1, value / fullScale)` instead of `value / max`. Without it, behaviour is unchanged (`/heatmap` keeps calling it with three arguments).
- `useGaze` store: `heat: boolean`.

- [ ] **Step 1: `heatmap.ts`** — add `fullScale`; update the file's header comment in one sentence.

- [ ] **Step 2: `store/gaze.ts`** — `heat: boolean` (doc comment: "Live heat layer over the app (off by default; never drawn during an experiment)"), initial `false`.

- [ ] **Step 3: `GazeHeat.tsx`**

- Returns `null` unless `useGaze(s => s.heat)` is true and `useExperiment(s => s.phase) === 'off'`.
- Otherwise a `<canvas className="gaze-heat" width={1440} height={900} aria-hidden />`.
- An interval every 250 ms reads `useGaze.getState().samples` and `useSession.getState().currentScreen` (not subscribed: no re-render per gaze point), keeps samples with `screen === currentScreen` and `ts >= Date.now() / 1000 - 30`, and calls `renderHeatmap(canvas, points, 40, 45)`. Scan `samples` from the end and stop at the first one older than 30 s (it can hold 50 000).
- Constants at the top: `WINDOW_S = 30`, `FULL_SCALE = 45` (about 3 s at 15 Hz on one spot), `REDRAW_MS = 250`.
- Header comment in the style of `GazeDot.tsx`.

- [ ] **Step 4: CSS** — `.gaze-heat { position: absolute; inset: 0; width: 1440px; height: 900px; pointer-events: none; z-index: 38; opacity: .6; }` next to `.gaze-dot` (above `.modal` 35, below `.cursor` 40, `.toast` 45, `.gaze-dot` 60).

- [ ] **Step 5: Sidebar toggle** — a `HeatToggle` component in `Sidebar.tsx`, rendered inside `.nav` after the `NAV` items, using `useFocusable('side-heat', { onSelect })` and the same `<a>` markup and `act` / `target` classes as `NavItem`: `🔥 Live heat` with `act` when on. `onSelect` flips `useGaze`'s `heat`. Check that `useFocusable`'s returned `props` make it work with a mouse click too, as `NavItem` does.

- [ ] **Step 6: Build**

Run: `cd ui && npm run build`
Expected: passes with no TypeScript errors.

- [ ] **Step 7: Check in the browser** (`npm run dev`, `http://localhost:5173`, Dev Simulator)

- Toggle off: "👀 Scan the screen" shows no heat.
- Toggle on, scan: heat appears where the scan went; a spot looked at longer is redder than a glance; 30 s after stopping it is gone.
- Navigate to another screen mid-heat: the new screen starts clean; going back within 30 s shows what is left of the first screen's heat.
- Open Help with the toggle on: the interface under the heat is still readable and clickable.
- Start an experiment (`/experiment`) with the toggle on: no heat is drawn.
- `/heatmap` still renders as before.

- [ ] **Step 8: Commit** `UI: live gaze heat layer with a sidebar toggle`

---

### Task 5: Project docs

**Files:**
- Modify: `RUBRIC-PHASE4.md` (rows 3 and 8; Camera row of the shared constants), `README.md`, `TASKS.md`

- [ ] **Step 1:** `RUBRIC-PHASE4.md` row 3: built in `unity/MaestroAR` (Vuforia Engine, two image targets, record + speaker locked to the cards) fed by the gesture module's virtual camera; the Python record is off at the demo (`--no-ar`); demo: show card 1, card 2, both, on a palm; still to do: install OBS + Unity, license key, print cards, live check. Row 8: add the live heat layer (sidebar → Live heat). Camera row: add `--no-virtual-cam` and `/state`.
- [ ] **Step 2:** `README.md`: add `unity/` to the repository map and one short section pointing to `unity/README.md`. `TASKS.md` Phase IV table: one new row for the Unity / Vuforia setup and live check, with an owner left for the team to fill in ("owner: to assign").
- [ ] **Step 3:** State plainly in both that the Unity scene has not been run yet.
- [ ] **Step 4: Commit** `Docs: Vuforia scene and live heat layer`
