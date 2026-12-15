# Maestro: context rules (Phase II agreement #3)

**Owners:** Hana (UI) and Marwan (context logic). **Status:** Confirmed by Marwan; no changes requested. These are the agreed context rules for the implementation.

**Rubric item:** *Load Different Content based on Context* (2 pts).

This file says which context, together with which gesture or user, loads which screen and content. It builds on:

- **Phase 1:** the eight screens in §1.10, the context rules in §1.6, and feedback and undo in §1.7.
- **Mazen's agreements:** the gesture names in [`gestures.md`](gestures.md) and the socket format in [`message-format.json`](message-format.json) (both in `docs/`).

The gesture names and message types below are taken from those files exactly.

---

## 1. Context signals

| # | Signal | Comes from | Message | Phase 1 origin |
|---|---|---|---|---|
| C1 | **Who is here.** Registered phones in range, with signal strength | Adel's Bluetooth module | `user_discovered`, `user_lost` | Replaces the printed ArUco user card (§1.4) |
| C2 | **Is anyone in front of the camera** | Mazen's gesture module | `presence_changed` | "Nobody in frame" (§1.6) |
| C3 | **Gesture mode:** hand or Maestro | Mazen's gesture module | `mode_changed` | New in Phase II |
| C4 | **Current screen and what is happening on it** | Hana's UI | `ui_state` *(new, see §6)* | Screen-aware hint strip (§1.9) |
| C5 | **Time of day** | Server clock | none | Home greeting "Good evening, Hana" (Figure 3) |

The **active user** is the one the session belongs to. Gestures carry no user. The server attaches the active user to each gesture (Mazen's decision).

---

## 2. Rules

Each rule has a trigger and a context condition, and produces one `load_content`. Unless a rule says otherwise, `trigger` is filled in as `{kind, value}` so the UI can show it in a toast.

### 2.1 Who is listening (C1)

| Rule | When | Condition | Then `load_content` | The user sees |
|---|---|---|---|---|
| **R1. Nobody known** | Start-up, or the last active user is lost | No registered phone in range | `screen: "users"`, `user_id: null` | "Who's listening?" with the five profiles and Guest. A phone badge shows on anyone whose phone is in range. |
| **R2. Sign in** | `user_discovered` | No active user | `screen: "home"`, `user_id: <id>`, `content: {greeting, suggested}` (see R8), `trigger: {kind: "user", value: <id>}` | Toast "Phone found: Hana · ✊ cancel" for 3 s, then Home for Hana. With several phones in range, the strongest signal wins. |
| **R3. Someone else arrives** | `user_discovered` | An active user exists and the newcomer is someone else | Screen does not change. `content: {newcomer: <id>}` | Tracking card shows "Mazen is nearby. Controls stay with Hana. 👍 to switch" for 5 s. This keeps Phase 1's rule: controls stay with the active user, and a newcomer takes over only on purpose. |
| **R4. Switch confirmed** | `thumb_up` or `check` | While the R3 prompt is showing | Same as R2, for the newcomer | Toast "Switched to Mazen · ✊ undo · 3 s" |
| **R5. Active user leaves** | `user_lost` for the active user | Another registered phone is still in range | R2 for the strongest remaining phone | Toast "Hana left. Switched to Mazen" |
| | | Nobody else in range | `action: "pause"`, then R1 | "Paused. Hana's phone left." |
| **R6. Guest** | `select` on the Guest tile | Screen is `users` | `screen: "home"`, `user_id: "guest"` | Home with default playlists. Guest saves nothing (Phase 1). |

### 2.2 Presence (C2), following Phase 1 §1.6 timings

| Rule | When | Then | The user sees |
|---|---|---|---|
| **R7a. Away** | `presence_changed {present: false}` lasting 10 s | `content: {overlay: "away"}` | UI dims. "Nobody here. Show ✋ to resume." |
| **R7b. Away for long** | Still absent at 60 s | `action: "pause"`, `content: {overlay: "away"}` | Music pauses. |
| **R7c. Back** | `presence_changed {present: true}` | `content: {overlay: null}`. If R7b paused the music, the next `open_palm` or `circle` sends `action: "resume"`. | UI brightens. The tracking card turns green. |

The gesture module waits 2 s before it reports "left", so R7a fires about 12 s after the person leaves.

### 2.3 Time of day (C5)

**R8. Personal Home content.** When Home loads (R2, R4, R5, R6), the context module adds:

- `content.greeting`:
  - "Good morning" from 05:00 to 11:59
  - "Good afternoon" from 12:00 to 17:59
  - "Good evening" from 18:00 to 22:59
  - "Good night" from 23:00 to 04:59
- `content.suggested`, a playlist picked for the time of day. Phase 1 used objects for these shortcuts (the cup opened Chill, the bottle opened Workout). In Phase II the time of day picks the playlist instead:
  - Morning: **Study Focus**
  - Afternoon: **Workout**
  - Evening: **Chill**
  - Night: **Late Night**

The suggested playlist is the first highlighted Quick-pick tile. Recently played, Your Playlists and Favorites are always that user's own.

### 2.4 Mode (C3)

**R9.** `mode_changed` never changes the screen. The UI updates:

- the mode badge on the tracking card,
- the gesture hint strip,
- the help screen, which leads with the current mode's gestures.

The UI can ask for a switch with `set_mode`.

### 2.5 Gestures by screen (C4)

The same gesture means different things on different screens. This follows the Phase 1 rule that list gestures win while the user is working in a list. Phase 1's hand cursor and dwell are gone, because the gesture module sends discrete gestures and no cursor position. A **highlight** (Phase 1's purple outline) is moved with gestures instead, like a TV remote.

Gestures come in pairs: hand mode / Maestro mode.

| Gesture pair | **Now Playing** (screen 3) | **Browse screens:** users, home, search, library, playlist, add_to_playlist, help | Any screen |
|---|---|---|---|
| `open_palm` / `circle` | `play_pause` | `play_pause` | Resumes after R7b |
| `thumb_right` / `swipe_right` | `next_track` | `focus_right`: next tile or cell in the row. From a row's last cell, nothing happens. | |
| `thumb_left` / `swipe_left` | `previous_track` | `focus_left`: previous tile or cell. From the first one, the highlight moves into the sidebar. | |
| `point_up` / `swipe_up` | `volume_up` | `focus_up`: previous row | |
| `point_down` / `swipe_down` | `volume_down` | `focus_down`: next row | |
| `thumb_up` / `check` | `like` (the playing song) | `select`: open or play the highlighted item, or confirm a dialog | Confirms R3 and dialogs |
| `thumb_down` / none | `unlike` (the playing song) | `unlike` the highlighted song, if it is a liked song | |
| `fist` / `z` | `back` | `back` | While an undo toast is showing, `back` means **undo** (Phase 1: "fist within 3 s = undo"). Closes dialogs and the help screen. |
| 🤟 held 1.5 s | Mode switch | Mode switch | Handled inside the gesture module. It sends `mode_changed`, never `gesture_detected`. |

What `select` does depends on what is highlighted:

| Highlighted item | `select` result |
|---|---|
| Profile tile | Sign in (R2 or R6) |
| Sidebar item | Open that screen |
| Playlist tile or row | Open the playlist |
| Song row | Play it and open Now Playing |
| ♥ cell on a row | Toggle favourite |
| ＋ cell on a row | Open Add to playlist for that song |
| Key on the on-screen keyboard | Type the key |
| Play all | Play the playlist |
| Help item | Open help |

How each screen is reached with this model:

- **Search:** the sidebar's Search item. Typing uses the on-screen keyboard: move the highlight to a key, then 👍. Results update after each letter, as in Phase 1. Voice is out of scope for Phase II.
- **Add to playlist:** the ＋ cell on any song row. Phase 1 used ✌️, which is not in the Phase II vocabulary (see §6, request 4).
- **Help:** the **Help** item in the sidebar. Phase 1 used 🤟, which now switches mode. Help also opens automatically the first time a user signs in on this device; Phase 1 reused the guide as the first-run tutorial.

---

## 3. Who does what

- **Context module (Marwan).** Receives every `gesture_detected`, the Bluetooth and presence messages, and `ui_state`. Applies R1–R9 and §2.5, and sends one `load_content` per decision. For gesture rules, `screen` is the current screen and `action` carries the result.
- **UI (Hana).** Only **acts** on `load_content`. It also shows `gesture_detected`, `mode_changed`, `presence_changed` and the Bluetooth messages in the tracking card **for feedback only**, so every gesture is acknowledged within 100 ms (Phase 1 §1.7) without waiting for the context module. It resolves focus actions and `select` itself, because only the UI knows what is highlighted. After any screen change it sends `ui_state`.
- **Server (Ahmed).** Forwards the messages above as described in §6.

---

## 4. `content` keys used in `load_content`

| Key | Type | Used by |
|---|---|---|
| `greeting` | string | R8 |
| `suggested` | string, a playlist name | R8 |
| `newcomer` | string, a user id, or `null` | R3 |
| `overlay` | `"away"` or `null` | R7 |
| `playlist` | string, a playlist id | Opening a playlist (as in Mazen's example `{"playlist": "Chill"}`) |
| `first_visit` | boolean | Opens help on first sign-in |
| `message` | string | Toast text for R3–R5 |

---

## 5. Worked examples

```json
{"type":"user_discovered","source":"bluetooth","ts":1793635199.0,"data":{"user_id":"U2","name":"Hana","device_address":"AA:BB:CC:DD:EE:02","rssi":-61}}
{"type":"load_content","source":"server","ts":1793635199.1,"data":{"screen":"home","user_id":"U2","action":"none","content":{"greeting":"Good evening","suggested":"Chill"},"trigger":{"kind":"user","value":"U2"}}}
{"type":"gesture_detected","source":"gesture","ts":1793635230.4,"data":{"gesture":"point_down","mode":"hand","duration_ms":500}}
{"type":"load_content","source":"server","ts":1793635230.45,"data":{"screen":"home","user_id":"U2","action":"focus_down","content":{},"trigger":{"kind":"gesture","value":"point_down"}}}
{"type":"presence_changed","source":"gesture","ts":1793635300.0,"data":{"present":false}}
{"type":"load_content","source":"server","ts":1793635310.0,"data":{"screen":"home","user_id":"U2","action":"none","content":{"overlay":"away"},"trigger":{"kind":"presence","value":"absent"}}}
```

---

## 6. Requested changes to agreement #2 (message format)

These are additive. Nothing that already works breaks.

1. **New `load_content.action` values:** `focus_up`, `focus_down`, `focus_left`, `focus_right`, `select`, `pause`, `resume`. Mazen owns the schema; Marwan sends these values.
2. **New message type `ui_state`** (source `ui`). `data`: `{screen, user_id, playing: bool, undo_open: bool}`. Sent after every screen change, so the context module always knows the current screen.
3. **Server routing to the UI** (Ahmed): forward `load_content`, `gesture_detected`, `mode_changed`, `presence_changed`, `user_discovered` and `user_lost`. Pass `set_mode` and `ui_state` from the UI on to the gesture module and the context module.
4. **Optional:** a `victory` hand pose (index and middle extended) for "Add to playlist", which would restore Phase 1's ✌️. Mazen's finger-state classifier can already tell which fingers are extended. Until it exists, the ＋ cell covers this.

## 7. Out of scope for Phase II

These are kept from Phase 1 as design, but nobody is building them now:

- object shortcuts (book, cup, bottle, phone),
- ArUco user cards,
- voice backup,
- low-light and distance checks,
- the two-palm gesture lock.

The rubric for Phase II does not include them. Bluetooth (C1) replaces user cards, and presence (C2) replaces the phone-call pause.

---

## 8. Phase IV: new context signals, rules R10–R16 and the context theme

Phase IV brings back object detection (now YOLO) and adds the face, emotion and gaze. **Every context signal now changes the look of the interface as well as its content**, through `content.theme` (§8.3). This answers the Phase II feedback: a female user, a male user, the morning and the evening must each *look* different, not only show different playlists.

### 8.1 New signals

| # | Signal | Comes from | Message |
|---|---|---|---|
| C6 | **Whose face** is in front of the camera; for unknown faces an estimated gender and age band | Gesture process, `vision/face` (YuNet + SFace; age/gender models) | `face_identified`, `face_lost` |
| C7 | **Facial expression** (8 FER+ classes, smoothed over 3 s) | `vision/emotion` | `emotion_changed` |
| C8 | **Objects** in view: cup, bottle, phone (YOLO11n + ByteTrack IDs) | `vision/objects` | `object_detected`, `object_lost` |
| C9 | **A shape drawn with an object** (its tracked path, $1 recognizer) | `vision/objects` | `object_gesture` |
| C10 | **Where the user looks** on the screen (calibrated gaze, 15 Hz) | `vision/gaze` | `gaze_point` (UI only) |
| C11 | **The user's profile:** gender and age band (U1–U5 in `backend/seed.py`) | Backend | none |

### 8.2 Rules

| Rule | When | Condition | Then `load_content` | The user sees |
|---|---|---|---|---|
| **R10. Face sign-in** | `face_identified` for U1–U5 | No active user | As R2, `trigger.kind: "face"` | Home for that user, in their theme. If their phone is also in range, the tracking card shows "Face ✓ Phone ✓". |
| **R10b. Face confirms** | `face_identified` | The face is the active user | `content.identity {user_id, face, phone}` | Identity badges on the tracking card |
| **R11. Unknown face** | `face_identified {user_id: "unknown"}` | No active user | R6 (Guest) with the estimated gender and age in the theme | Guest Home, themed for the person in front of the camera |
| **R11b. Guest leaves** | `face_lost` for the guest | 20 s with no face | **Delete** the guest's data (`DELETE /users/guest/data`), then R1 | "Who's listening?" |
| **R12. Cup** | `object_detected {cup}` | A user is active | `screen: playlist`, `content.playlist: "Study Focus"`, `message: "☕ Cup seen: Study Focus"`, tint `focus` | Study Focus opens in a warm coffee tint |
| **R12. Bottle** | `object_detected {bottle}` | A user is active | Workout, tint `energetic` | Workout opens in an energetic orange tint |
| **R12. Phone** | `cell phone` in view for 2 s | Music playing | `action: pause`, toast "Phone call? Paused" | Music pauses (Phase 1's phone-call rule, back) |
| **R12c. Object gone** | `object_lost` | | Theme without the object tint | The tint fades out |
| **R13. Emotion** | `emotion_changed` | At most one change per 10 s | `content.emotion`, `suggested`, tint | Happy → golden tint, suggests Happy Moments. Sad → soft blue, suggests Comfort. Angry/disgust → calming green, suggests Calm. Surprise → violet. Neutral → no tint. |
| **R13-C. Create** | Happy for 5 s while a song plays | | **Create** "Happy Moments" if missing and add the song; toast with ✊ Undo | "😊 Added to Happy Moments · ✊ Undo" |
| **R13-D. Delete** | A skip (`next_track`) within 10 s of an angry or disgusted expression | A playlist is playing | `content.confirm {op: remove_song, playlist_id, song_id, text}`: the UI asks first, 👍 **deletes** the song from that playlist (✊ within 3 s undoes), ✊ keeps it. Heuristic evaluation F1: a deletion inferred from a facial expression is never silent. | "Remove “Glasshouse” from Chill? 👍 Remove · ✊ Keep it" |
| **R8-U. Update** | The time band changes, or a user signs in during a new band | | **Update** the user's mix: rename "Daily Mix 1" to "Morning / Afternoon / Evening / Night Mix" and refill it with songs of the band's mood | The mix tile renames itself and the whole theme changes |
| **R14. Gaze** | `gaze_point` (in the UI) | Gaze calibrated | Looking at an item for 0.8 s moves the highlight there; the item you look at grows; Home's quick picks are ordered by how long you looked at them | The highlight follows your eyes; 👍 selects |
| **R15. Age** | Age band `senior` (profile, or estimated) | | Theme scale 1.25 | Bigger text and buttons, more contrast (Phase 1 persona Karim) |
| **R16. Object gesture** | `object_gesture` | | The same action as the matching arm gesture (circle = play/pause, swipes = next/previous/volume, check = like, z = back) | Circle a bottle in the air to pause |

### 8.3 Context theme (`content.theme`)

Every `load_content` carries `content.theme = {base, accent, tint, scale}`. The UI maps the names to colours in `ui/src/config/themes.ts`, the only place theme colours live, and fades between themes in 600 ms.

| Part | Decided by | Values |
|---|---|---|
| `base` (background, panels, sidebar, player bar) | Time of day (R8 bands) | `morning` warm sunrise slate · `afternoon` bright cool slate · `evening` the mockups' deep purple night · `night` near-black, dimmed, low blue |
| `accent` (logo, headings, tiles, progress, art glow) | Gender: profile for U1–U5, estimated for guests | `female` rose/pink family · `male` blue/teal family · `neutral` the mockups' purple |
| `tint` (a colour wash and glow over the whole screen) | Object in view, else emotion | `focus` (cup), `energetic` (bottle), `happy`, `sad`, `angry`, `surprise`, or none |
| `scale` | Age band | `1.0`, or `1.25` for seniors |

**Never themed:** gesture feedback stays purple `#7C5CFF` (highlight, hint chips, gesture glow) and OK stays green `#3DDC97` in every theme, so a recognised gesture always looks the same.

### 8.4 New `content` keys

| Key | Type | Used by |
|---|---|---|
| `theme` | `{base, accent, tint, scale}` | Every rule |
| `emotion` | string | R13 |
| `object` | string or null | R12 |
| `identity` | `{user_id, face, phone}` | R10b |
| `toast` | `{text, emoji, undo?: {op, playlist_id, song_id}}` | CRUD rules: the UI shows it and runs `undo` on ✊ within 3 s |
| `refresh` | boolean | CRUD rules: the UI reloads its data |
| `confirm` | `{op, playlist_id, song_id, text}` | R13-D: a deletion the UI asks 👍 / ✊ about before doing it |
