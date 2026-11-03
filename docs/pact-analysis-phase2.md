# Maestro: PACT analysis (Phase II update)

**HCI Project, Phase II, Fall 2026.** Author: Marwan Ismail (246069).
**Rubric item:** PACT Analysis.

Phase 1 (sections 3.2 to 3.6) set out who Maestro is for, what they do, where, and with what technology. That analysis still holds for people and activities. This update records what Phase II changed and how each change affects the design. The personas are unchanged: **Nour** (hands covered in flour while cooking) and **Karim** (limited hand dexterity, 1.5 m from the screen).

## Summary of changes

| Phase 1 | Phase II | Why |
|---|---|---|
| Users identified by a printed ArUco card | Users identified by their **phone over Bluetooth** | Needs no gesture or card; works with flour on the hands |
| Hand cursor and 1.5 s dwell | **Highlight** moved by gestures, like a TV remote | The gesture module sends discrete gestures, not a cursor position |
| Object shortcuts (cup, bottle, book, phone) | **Presence** and **time of day** pick the content | Object detection is not built in Phase II |
| One gesture set (open palm, swipes, pinch...) | **Two gesture modes:** hand poses and Maestro arm gestures | Gives a simple mode and a "conduct with your arm" mode |
| Voice backup | Not built | Out of scope for Phase II |
| Camera-only context rules (light, distance) | Out of scope; context comes from Bluetooth, presence, mode, current screen and time | See `docs/context-rules.md` section 7 |

## P: People

**Unchanged:** everyday listeners aged roughly 18 to 65 whose hands or attention are busy. Physical differences (hand size, dexterity, arm strength), little gesture experience, privacy worries about a camera and shared devices all still apply.

**What Phase II changes**
- **Sign-in is now passive.** Nour's phone is in her pocket, so she is signed in without holding up a card. This helps her and Karim, who both avoid fiddly actions.
- **Bystanders cannot take over.** If a second registered phone arrives, the controls stay with the active user. The newcomer only takes over when the active user confirms with a thumbs up within 5 seconds (rules R3 and R4). This keeps the Phase 1 rule for shared spaces.
- **Two modes suit two kinds of user.** Hand mode (held poses) needs little arm movement, which suits Karim. Maestro mode (arm gestures) is the more playful option.
- **Larger risk:** anyone whose phone is not registered, or who has no phone, cannot be recognised and has to use the Guest profile.

## A: Activities

**Unchanged:** play/pause, next/previous, volume, favourite, add to playlist, search, open library or a playlist, switch user. They are still short, frequent, one-step actions.

**What Phase II changes**
- **The same gesture means different things on different screens.** On Now Playing, gestures control the player (next, volume, like). On every other screen they move the highlight and select (`focus_*`, `select`). This follows Phase 1's rule that list gestures win while the user is working in a list.
- **Fewer gestures to learn.** 15 gestures (8 hand poses, 7 arm gestures) are paired by meaning, so the hand and Maestro modes do the same jobs.
- **Undo is kept.** A fist within 3 seconds cancels a sign-in or switch, or undoes the last change.
- **Search and Add to playlist are slower.** There is no voice and no victory sign. Typing uses the on-screen keyboard with the highlight, and Add to playlist is reached from the + cell on a song row. This is the main cost of the Phase II scope.
- **Help moved.** The love-you sign now switches mode, so Help opens from the sidebar and automatically on a user's first sign-in.

## C: Context

**Unchanged:** kitchen, living room, desk or gym; shared rooms; variable light and noise.

**What Phase II changes.** The context module reads these signals:

| Signal | Source | What the context module does |
|---|---|---|
| Registered phones in range (`user_discovered`, `user_lost`) | Bluetooth module (Adel) | Signs in the strongest phone; shows a switch prompt for a newcomer; falls back to the next phone or to "Who's listening?" |
| Someone in front of the camera (`presence_changed`) | Gesture module (Mazen) | Dims the UI after 10 s and pauses after 60 s; resumes on the next open palm or circle |
| Gesture mode (`mode_changed`) | Gesture module (Mazen) | Remembered; never changes the screen |
| Current screen and state (`ui_state`) | UI (Hana) | Lets the module give each gesture the right meaning for the screen |
| Time of day | Computer clock | Chooses the Home greeting and the suggested playlist (morning: Study Focus; afternoon: Workout; evening: Chill; night: Late Night) |

**Not built in Phase II:** low-light, too-close and too-far checks, and the two-palm lock. These stay as Phase 1 design only, so they should not be claimed as working.

**Timing note.** The gesture module reports "left" after about 2 s, so the 10 s dim fires about 12 s after the person leaves. The context module checks its timers once a second, so they can fire up to about 1 s late. This is acceptable for a music player.

## T: Technology

| Part | Phase 1 | Phase II |
|---|---|---|
| Camera input | MediaPipe hand landmarks and gesture recognizer | MediaPipe Hands/Pose skeleton tracking, with **DollarPy** for the arm gestures |
| User identity | ArUco cards (OpenCV) | **Bluetooth** (BLE advertised name `MAESTRO-Un`, read by the Bluetooth module) |
| Objects | EfficientDet object detector | Not used |
| Voice | Vosk | Not used |
| Communication | Not specified | **TCP socket server**, newline-delimited JSON, shared message format |
| Interface | Desktop screen | Web app (React) joined to the socket server by a WebSocket bridge |
| Decision layer | Not specified | **Context module** (Python): a plain `ContextEngine` class that takes one message and returns `load_content` messages |

**Design choices that follow from the technology**
- Every module is a client of one server and reconnects every 2 s, so start order does not matter.
- The context engine uses only the standard library and has no sockets of its own, so its 29 tests run offline without a camera or Bluetooth adapter.
- The rules are lookup tables (`INTENT`, `ACTIONS`, `TIME_OF_DAY`) and timing constants, so a rule change does not need new logic.
- The UI keeps a built-in copy of the rules, so the demo still works if the context module is late.

**Limits to state honestly**
- The Bluetooth module was tested only offline and with a mock scanner until it is run with real phones. The same applies to the full chain until the integration test is done.
- Phone addresses change for privacy, which is why the module matches on an advertised name instead.
- The context module does not check `user_id` values against a registry.

## How Phase II confirmed or changed the Phase 1 design

| Phase 1 design intent | Phase II outcome |
|---|---|
| One gesture does one action | Kept. Each gesture produces at most one `load_content`. |
| Back is always available; Home is the dead end | Kept. Fist or Z goes back, and also undoes while an undo toast is showing. |
| Nobody in frame: dim, then pause | Kept, with the 10 s and 60 s timings. Resume needs a deliberate open palm or circle. |
| Controls stay with the active user | Kept through the Bluetooth switch prompt (R3, R4). |
| Cheap mistakes: undo within 3 s | Kept for sign-in, switches and changes made in the UI. |
| Gestures need to be learnable and forgiving | Partly changed: 15 gestures in two modes. The mode switch (hold the love-you sign for 1.5 s) is one more thing to learn. |
| Four input routes cover each other's weak points | Reduced to gestures and Bluetooth. If the camera fails there is no voice fallback. |
