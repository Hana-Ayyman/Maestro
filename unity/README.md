# Maestro AR: the Vuforia scene

Two printed cards are two surfaces. Show a card to the webcam and its object appears **on the card** and stays on it when you move or tilt it, or rest it on your hand:

| Card | Object | While Maestro plays |
|---|---|---|
| `card-record.png` | A vinyl record lying on the card. Its label shows the current song. | It spins at 33⅓ rpm |
| `card-speaker.png` | A speaker standing on the card | Its cone pulses |

Both cards can be in view at once. When Maestro is paused, or not running, both objects are still and the label reads "Maestro".

**Status: not run yet.** The script was written against the Vuforia Engine 11.4 documentation on a PC without Unity, and Vuforia reading the virtual camera has not been tried either. Step 8 is the first real run of both. If something is off, see "If it does not work" below; it includes two other ways to give Vuforia the camera.

## How it fits with Maestro

Only one program can open the webcam, and Maestro's gesture module has it. So the gesture module also republishes the raw camera picture as a **virtual camera**, for Vuforia to read. The aim is that gestures, gaze, face and this scene all run at the same time, on one laptop, with one webcam (to be confirmed in step 8).

```
webcam -> gesture module -> hand gestures, gaze, face, emotion, YOLO
                         -> virtual camera            -> Unity + Vuforia (this scene)
                         -> http://127.0.0.1:8766/state -> Unity (is music playing? which song?)
```

Files:

- `MaestroAR/Assets/Maestro/MaestroAR.cs`: the whole scene logic (creates the two image targets, builds the two objects, asks Maestro what is playing).
- `MaestroAR/Assets/StreamingAssets/Cards/`: the two card pictures. `make_cards.py` regenerates them.

## Setup (once)

Versions read from Vuforia's release notes on 18 Dec 2026: **Vuforia Engine 11.4.4**, which needs **Unity 6 LTS, 6000.0.38f1 or newer**. Check developer.vuforia.com if a newer Vuforia is out.

1. **OBS Studio.** Install it from obsproject.com. It is only needed for its virtual camera driver; OBS should not have to be running (if the camera does not appear in step 6, open OBS once and click *Start Virtual Camera*, then *Stop*, and try again). Then, in the repo, run `setup.bat` again (or `.venv\Scripts\pip install -r requirements.txt`): this adds `pyvirtualcam`.
2. **Unity.** Install Unity Hub, and in it a **Unity 6 LTS** editor (6000.0.38f1 or newer). No extra build modules are needed.
3. **Open the project.** Unity Hub → *Add* → *Add project from disk* → choose the `unity/MaestroAR` folder → open it. Unity creates the rest of the project (this takes a few minutes the first time).
4. **Vuforia Engine and a license key.**
   - Create a free account at developer.vuforia.com.
   - Download "Add Vuforia Engine to a Unity project" from developer.vuforia.com/downloads/sdk. In Unity: *Assets → Import Package → Custom Package…*, choose the file, *Import*, and *Update* if a window asks.
   - On the website, open *Plan & Licenses* and choose *Generate Basic License* (free). Copy the key.
   - The key is pasted in step 6. It is personal: it is saved in `Assets/Resources/VuforiaConfiguration.asset`, which this project's `.gitignore` leaves out. Do not commit it.
5. **The scene.** *File → New Scene* (Basic). In the Hierarchy:
   - delete **Main Camera**;
   - right-click → *Vuforia Engine → AR Camera*;
   - right-click → *Create Empty*, name it `MaestroAR`, and drag `Assets/Maestro/MaestroAR.cs` onto it.
   - *File → Save As…* → `Assets/Maestro/MaestroAR.unity`.
6. **Vuforia Configuration.** Select **ARCamera** → *Open Vuforia Engine configuration* (or Ctrl+Shift+V):
   - **App License Key:** paste your key;
   - **Max Simultaneous Image Targets:** 2;
   - **Play Mode → Play Mode Type:** Webcam (not Simulator: targets made by script do not work there); **Camera Device:** the OBS virtual camera.
   - *Edit → Project Settings → Player → Resolution and Presentation → Run In Background:* on, so the scene keeps running when the web app is in front.
7. **Print the cards.** Print `card-record.png` and `card-speaker.png` at **12 cm wide**, on matte paper (glossy paper reflects light and breaks tracking). Glue them on card so they stay flat.

## First check (10 minutes)

8. Run `start-maestro.bat` and wait for the app. Then press **Play** in Unity.
   - The Game view shows the webcam picture. If it does, the virtual camera works.
   - Hold up the record card: the record lies on it. Tilt and move the card: the record follows.
   - Hold up the speaker card as well: both objects show at once.
   - Play a song in Maestro: the record spins, the speaker pulses, and the label shows the song. Pause: both stop.

Once the project opens and the scene works, commit what Unity created (`Assets/**/*.meta`, `Packages/`, `ProjectSettings/`, the scene) so teammates can skip step 5.

## If it does not work

| What you see | What to do |
|---|---|
| The gesture window prints `virtual camera OFF (…)` | OBS Studio or `pyvirtualcam` is missing: step 1. Maestro itself still works without it. |
| The OBS virtual camera is not in the *Camera Device* list, or the Game view is black | **Plan B:** Windows Settings → Bluetooth & devices → Cameras → your webcam → turn on the option that lets several apps use the camera at once; then choose the real webcam as *Camera Device*. **Plan C:** close the "Maestro - gesture camera" window while you show the AR, and choose the real webcam (gestures and gaze are off meanwhile). |
| The camera shows, but no object appears on a card | Check the license key (Unity's Console says so if it is missing), better light, card flat and closer. The Console also prints an error if a card picture is missing. |
| An object lies on its side or is far too big or small | The script assumes the card lies in the target's X-Z plane with +Y up and one unit = one metre (see the comment at the top of `MaestroAR.cs`). Tell whoever maintains the script what you see. |
| The song text does not fit the label | Select the `MaestroAR` object and change **Label Text Scale**. |
| The objects never move | Unity's Console says `no answer from http://127.0.0.1:8766/state`: Maestro's gesture module is not running. |

## At the demo

- **Showing the speaker.** Its cone is on the front of the box, the side towards the card's bottom edge. Lay the card flat (on the table or your palm) with its bottom edge towards the camera, so the camera sees the front. Held up facing the camera, you see the top of the box.
- **Holding a card.** The gesture module still sees the hand under a card, and an open palm means play / pause. Rest the card on the palm so it covers it, or hold it by the edge, if playback toggles when you show a card.
- **Two windows.** Keep the web app maximised (gaze is calibrated to it). Switch to Unity with Alt+Tab, or put Unity on a second monitor if there is one.
- **Range.** If a card is lost at arm's length, hold it closer or print it larger (and set **Card Width Metres** on the `MaestroAR` object to the new printed width).
- The old floating record in the app's camera card is turned off (`--no-ar` in `start-maestro.bat`); this scene is the AR.
