# Maestro AR: the Vuforia scene

Two printed cards are two surfaces. Show a card to the webcam and its object appears **on the card** and stays on it when you move or tilt it, or rest it on your hand:

| Card | Object | While Maestro plays |
|---|---|---|
| `card-record.png` | A vinyl record lying on the card. Its label shows the current song. | It spins at 33⅓ rpm |
| `card-speaker.png` | A speaker lying on the card, cones facing up | Its cone pulses |

Both cards can be in view at once. When Maestro is paused, or not running, both objects are still and the label reads "Maestro".

**Status (19 Dec 2026):** runs in Unity 6000.0.63f1 with Vuforia 11.4.4, started by `start-maestro.bat`. Vuforia reads Maestro's virtual camera, both cards are found, and the objects are drawn into the camera card of the Maestro web app (picture: `docs/images/ar-vuforia-two-cards.jpg`, made with a synthetic camera picture of the two cards). An object disappears with its card. **Not yet checked:** printed cards. Known limit: a card shown on a phone screen is only found when it roughly faces the camera; see "At the demo".

## How it fits with Maestro

Only one program can open the webcam, and Maestro's gesture module has it. So the gesture module also republishes the raw camera picture as a **virtual camera**, for Vuforia to read. The aim is that gestures, gaze, face and this scene all run at the same time, on one laptop, with one webcam (to be confirmed in step 7).

```
webcam -> gesture module -> hand gestures, gaze, face, emotion, YOLO
                         -> virtual camera            -> Unity + Vuforia (this scene)
                         -> http://127.0.0.1:8766/state -> Unity (is music playing? which song?)
```

Files:

- `MaestroAR/Assets/Maestro/MaestroAR.cs`: the whole scene logic (creates the two image targets, builds the two objects, asks Maestro what is playing).
- `MaestroAR/Assets/StreamingAssets/Cards/`: the two card pictures. `make_cards.py` regenerates them.
- `MaestroAR/Assets/Maestro/Editor/MaestroSceneSetup.cs`: builds the scene (menu *Maestro → Create AR scene*).
- `add_vuforia.py`: puts the downloaded Vuforia package into the project.

## Setup (once)

Versions used: **Vuforia Engine 11.4.4** with **Unity 6.0 LTS, 6000.0.63f1** (Vuforia 11.4.4 needs 6000.0.38f1 or newer).

1. **OBS Studio.** Install it from obsproject.com. It is only needed for its virtual camera driver; OBS should not have to be running (if the camera does not appear in step 5, open OBS once and click *Start Virtual Camera*, then *Stop*, and try again). Then, in the repo, run `setup.bat` again (or `.venv\Scripts\pip install -r requirements.txt`): this adds `pyvirtualcam`.
2. **Unity.** Install Unity Hub and the **6000.0.63f1** editor (`winget install Unity.UnityHub`, then `winget install Unity.Unity.6000 --version 6000.0.63f1`, or through Unity Hub). Sign in to Unity Hub and activate the free Personal licence.
3. **Vuforia Engine.** Create a free account at developer.vuforia.com. On developer.vuforia.com/downloads/sdk, under *Download for Unity*, download `add-vuforia-package-11-4-4.unitypackage` (the file name link, not "Download SHA-256"). Then, from the repo root:

   ```
   .venv\Scripts\python unity\add_vuforia.py C:\Users\you\Downloads\add-vuforia-package-11-4-4.unitypackage
   ```

   This puts the Vuforia package (about 140 MB, not in git) where the project expects it. Do this **before** opening the project: without it the project has compile errors.
4. **Open the project.** Unity Hub → *Add* → *Add project from disk* → `unity/MaestroAR` → open it (a few minutes the first time). Then open the scene `Assets/Maestro/MaestroAR.unity`. It is already built: an **ARCamera** and a **MaestroAR** object. (Menu *Maestro → Create AR scene* rebuilds it and resets the Vuforia options below.)
5. **License key and camera.** On the Vuforia website, open *Plan & Licenses* and choose *Generate Basic License* (free); copy the key. In Unity select **ARCamera** → *Open Vuforia Engine configuration* (or Ctrl+Shift+V) and:
   - **App License Key:** paste your key. It is personal: it is saved in `Assets/Resources/VuforiaConfiguration.asset`, which `.gitignore` leaves out. Do not commit it.
   - **Play Mode Type:** Webcam (not Simulator: targets made by script do not work there); **Camera Device:** *OBS Virtual Camera*.
   - **Max Simultaneous Image Targets:** 2 (already set).
6. **Print the cards.** Print `card-record.png` and `card-speaker.png` (in `MaestroAR/Assets/StreamingAssets/Cards/`) at **12 cm wide**, on matte paper (glossy paper reflects light and breaks tracking). Glue them on card so they stay flat.

## First check (10 minutes)

7. Run `start-maestro.bat` and wait for the app. It also starts Unity with the scene already playing (about a minute; nothing to click). Leave the Unity window open behind the app: do not minimise it. To start the scene by hand instead: menu **Maestro → Play AR scene**.
   - Watch the **camera card** in the Maestro app (top right). The objects are drawn there. Unity's Game view shows the same camera picture.
   - Hold up the record card: the record lies on it. Tilt and move the card: the record follows.
   - Hold up the speaker card as well: both objects show at once.
   - Play a song in Maestro: the record spins, the speaker pulses, and the label shows the song. Pause: both stop.

## If it does not work

| What you see | What to do |
|---|---|
| *Failed to initialize Vuforia Engine* (`DRIVER_CONFIG_LOAD_ERROR`, "Failed to open dynamic library UnityDriver.dll" in the Editor log) | Unity had not loaded Vuforia's camera driver after a fresh start. `Assets/Maestro/VuforiaDriverPreload.cs` now loads it before Play; the Console should say *Vuforia camera driver loaded*. If it warns instead, run `python unity/add_vuforia.py` again. |
| *No valid Unity Editor license found* | Unity Hub is closed or signed out. Unity gets its licence from Hub, only while Hub is running. Open Unity Hub, check that you are signed in, then restart Maestro. `start-maestro.bat` opens Hub by itself. |
| Objects show in Unity but not in the app's camera card | Unity must be playing and not minimised, and Maestro must be running (`http://127.0.0.1:8766/state` answers). `stop-maestro.bat`, then `start-maestro.bat`. |
| The gesture window prints `virtual camera OFF (…)` | OBS Studio or `pyvirtualcam` is missing: step 1. Maestro itself still works without it. |
| The OBS virtual camera is not in the *Camera Device* list, or the Game view is black | **Plan B:** Windows Settings → Bluetooth & devices → Cameras → your webcam → turn on the option that lets several apps use the camera at once; then choose the real webcam as *Camera Device*. **Plan C:** close the "Maestro - gesture camera" window while you show the AR, and choose the real webcam (gestures and gaze are off meanwhile). |
| The camera shows, but no object appears on a card | Check the license key (Unity's Console says so if it is missing), better light, card flat and closer. The Console also prints an error if a card picture is missing. |
| An object lies on its side or is far too big or small | The script assumes the card lies in the target's X-Z plane with +Y up and one unit = one metre (see the comment at the top of `MaestroAR.cs`). Tell whoever maintains the script what you see. |
| The song text does not fit the label | Select the `MaestroAR` object and change **Label Text Scale**. |
| The objects never move | Unity's Console says `no answer from http://127.0.0.1:8766/state`: Maestro's gesture module is not running. |

## At the demo

- **Showing the speaker.** It lies on its back with the cones facing up out of the card, so hold the card up facing the camera, like the record.
- **Holding a card.** The gesture module still sees the hand under a card, and an open palm means play / pause. Rest the card on the palm so it covers it, or hold it by the edge, if playback toggles when you show a card.
- **Two windows.** Keep the web app maximised (gaze is calibrated to it) and watch its camera card. Unity only has to stay open behind it. `stop-maestro.bat` closes the Unity it started.
- **Tilt.** Vuforia loses a card that is tilted too far away from the camera, and a phone screen is worse than paper (glare, and the picture is small). Use the printed 12 cm matte cards, and keep the card tilted towards the camera rather than fully flat under it.
- **Range.** If a card is lost at arm's length, hold it closer or print it larger (and set **Card Width Metres** on the `MaestroAR` object to the new printed width).
- The old floating record is turned off (`--no-ar` in `start-maestro.bat`); the objects in the app's camera card come from this scene. Text on the record's label reads mirrored there, because the camera card is a mirror view.
