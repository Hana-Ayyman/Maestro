# Scenario: "Cooking dinner with Maestro", Phase II (Hana)

**Rubric item:** *Scenario* (1 pt).

This continues the Phase 1 scenario (§3.7) with the same persona, place and goal. What changes is how Maestro works now:

- the phone in Nour's pocket signs her in,
- the gestures are the Phase II hand poses and Maestro-mode arm gestures,
- every step travels over the team's socket,
- the content changes with the context.

Every step names the real screen (Phase 1 §1.10 numbering) and the real message, so the scenario can be acted out at the demo.

## Persona and setting

**Nour Khaled, 24, junior graphic designer** (Phase 1 Persona 1).

- **Place:** the family kitchen, on a Sunday evening.
- **Setup:** the laptop is on the counter about 1 m away, with the webcam facing her.
- **Her hands:** covered in flour, so she cannot touch anything.
- **Her phone:** in her apron pocket, with Bluetooth on and running the Maestro advertiser (`MAESTRO-U2`).
- **Her brother Omar:** also has Maestro set up on his phone.

In the live demo, Nour's profile is played by Hana (U2) and Omar's by Mazen (U3). Phase 1 likewise used a demo profile for the mockups.

## Main scenario

Context rules (R1–R9) are defined in [context-rules.md](context-rules.md).

| # | What happens | Input | Messages on the socket | Screen | What Maestro does and shows |
|---|---|---|---|---|---|
| 1 | Nour walks into the kitchen. Maestro is open on **Who's listening?** | Her phone comes into range (Bluetooth) | `user_discovered {U2, rssi −62}` → `load_content {home, U2, greeting "Good evening", suggested "Chill"}` | 1 → 2 | Toast "Phone found: Nour · ✊ cancel". Home greets her with "Good evening, Nour", and **Chill**, the evening pick, is the first tile, already highlighted (R2, R8). The tracking card shows her phone chip. She did not lift a finger. |
| 2 | She wants calm music, and Chill is already highlighted | 👍 thumbs up (hand mode), then 👍 on **Play all** | `gesture_detected {thumb_up}` → `load_content {action: "select"}`, twice | 2 → 6 → 3 | The thumbs-up chip glows within 100 ms with a soft click. Chill opens; the second 👍 plays it, and Now Playing shows *Midnight Orchard*. |
| 3 | The music is too loud | ☝️ point down, shown 3 times | `gesture_detected {point_down}` → `load_content {action: "volume_down"}` ×3 | 3 | The volume panel shows 74 % → 64 % → 54 %, and the louder/softer rail moves. In Phase 1 this was a pinch; the pointing finger needs no fine control. |
| 4 | She likes the song | 👍 thumbs up | `… {action: "like"}` | 3 | The heart fills, a chime plays, and a toast reads "Added to Favorites · ✊ Undo · 3 s". |
| 5 | She doesn't like the next one either | 👉 thumb right, twice | `… {action: "next_track"}` ×2 | 3 | Toast "Next: Neon Tides", then "Next: Glasshouse", each with a short tick. |
| 6 | Omar comes in to grab water, phone in his pocket, and waves at the laptop | His phone comes into range; a moving hand | `user_discovered {U3}` → `load_content {content: {newcomer: "U3"}}`. The wave sends nothing: a moving hand never fires. | 3 | Tracking card: "Omar is nearby. Controls stay with Nour. 👍 to switch" (R3). Nour ignores it, so after 5 s it fades and nothing changes. |
| 7 | The dough has to rest for 10 minutes, so Nour tries **Maestro mode** for fun | 🤟 held 1.5 s | `mode_changed {maestro}` | 3 | The badge flips to 🎼 Maestro, toast "Maestro mode: conduct with your arm". The hint strip now shows swipes, circle, ✓ and Z (R9). |
| 8 | She "conducts": raises her hand above the line, waits for READY, and draws a circle in the air | Arm gesture, classified by DollarPy | `gesture_detected {circle, mode: maestro, score 0.62}` → `{action: "play_pause"}` | 3 | Music pauses. She draws another circle to resume, then swipes right to skip. MediaPipe Pose tracks her wrist, and DollarPy classifies the shape. |
| 9 | Her arm gets tired, so she goes back to hand mode | 🤟 held 1.5 s | `mode_changed {hand}` | 3 | Badge back to ✋ Hand. |
| 10 | She wants to save *Glasshouse* to her **Rainy Days** playlist | ✊ back; ☝️ down to the Glasshouse row; 👉 ×2 to its ＋ cell; 👍 | `back`, `focus_down`, `focus_right` ×2, `select` | 3 → 6 → 7 | The purple highlight moves row by row. **Add to playlist** opens over a dimmed background. |
| 11 | She picks Rainy Days | ☝️ down ×5; 👍 | `focus_down` ×5, `select` | 7 → 6 | Chime, toast "Added to Rainy Days · ✊ Undo · 3 s". |
| 12 | She wants one particular song, *Midnight Orchard* | 👈 to the sidebar; ☝️ down to **Search**; 👍. Then on the keyboard, move to M and 👍, then I. | `focus_left`, `focus_down`, `select` … | 6 → 4 | The on-screen keyboard: each letter appears at once. After "MI", suggestions show *Midnight Orchard*. A 👍 on it plays it (4 → 3). Typing is slow, which Phase 1 §1.8 already flagged, so suggestions come early. |
| 13 | She carries the food to the dining table, out of the camera's view | Nobody in frame | `presence_changed {present: false}` | any | After 10 s the UI dims: "Nobody here. Show ✋ to resume" (R7a). After 60 s the music pauses (R7b). |
| 14 | She comes back to clean up | ✋ open palm | `presence_changed {true}`, then `gesture_detected {open_palm}` → `{action: "resume"}` | any | The UI brightens, the tracking card turns green, and the music resumes (R7c). |
| 15 | She goes out for a walk with her phone. Omar is still in the living room next door. | Her phone goes out of range | `user_lost {U2}` → `load_content {home, U3}` | 2 | After 20 s without her phone: toast "Nour left. Switched to Omar". Home now shows Omar's playlists and favourites (R5). |

**Result.** Nour ran a whole cooking session without touching the laptop.

- **Who:** her phone signed her in, and the same phone signed her out.
- **When:** the time of day picked the playlist.
- **Where:** being away from the camera dimmed the screen and then paused the music.
- **Brother:** her brother's arrival did not take over her music.
- **Mode:** she could switch between the precise hand mode and the expressive Maestro mode.

Every action that changed data could be undone with a fist within 3 s, as in Phase 1.

## Variant: Karim in his armchair (Phase 1 Persona 2)

Karim (61) has arthritis and sits about 1.5 m from the laptop.

- **Sign-in:** his phone was paired with the laptop once, so the `classic` Bluetooth scanner recognises it without any app ([bluetooth/DESIGN.md](../bluetooth/DESIGN.md) §2). He is signed in when he sits down.
- **Volume without a pinch:** Phase 1 §3.8 flagged the pinch as the weakest point for him. In Phase II, volume is a pointing finger held still for half a second, which needs no fine finger control.
- **Nothing to aim at:** there is no cursor to hold steady over small targets. The highlight jumps from tile to tile, and the tiles are 150 px or larger. Text is 20 px or larger, readable at 1.5 m.
- **Stays in hand mode:** Maestro mode means raising his arm above chest height, which is tiring for long sessions (Jang et al., 2017). The hand poses work with his elbow resting on the armrest.
- **Resting:** Phase 1's two-palm lock is not in Phase II. A pose must be held still for 0.5 s, and a moving hand never fires, so when he rests his hands in his lap nothing happens. A dedicated lock is listed as future work (Survey & Critical Analysis §5).

## Rubric coverage

| Rubric item | Shown in step(s) |
|---|---|
| Track human skeleton (MediaPipe) and classify movement (DollarPy) | 2–5, 10–12, 14 (MediaPipe Hands poses); 7–9 (MediaPipe Pose and DollarPy) |
| Bluetooth: capture the user ID and discover | 1, 6, 15; Karim variant |
| Socket programming | Every step: each row lists its socket messages |
| Load different content based on context | 1 (user and time of day), 6 (newcomer), 7 (mode), 10–12 (screen), 13–14 (presence), 15 (user left) |
| Implementation of Figma interface | Screens 1, 2, 3, 4, 6, 7 appear in order. 5 (Library) and 8 (Help) are reached from the sidebar. |

---

## Phase IV: "Breakfast with Maestro" (the next morning)

Same kitchen, same Nour, **the next morning at 08:10**. Phase IV adds face identification, facial expression, object detection with YOLO, the AR record, gaze and context-driven CRUD. Every step names its rule ([context-rules.md §8](context-rules.md)) and what *looks* different, because each context now changes the theme as well as the content.

| # | What happens | Input | Messages | What Maestro does and shows |
|---|---|---|---|---|
| 16 | Nour walks in; her phone is charging in the bedroom | Her **face** in front of the webcam | `face_identified {U2, score 0.58}` → `load_content {home, U2, theme {morning, female}}` | No phone needed: **R10** signs her in by face. Home greets "Good morning, Nour". The whole interface is in the **morning theme** (warm sunrise slate) with her **rose accent** (R8, female profile). Yesterday evening was deep purple. |
| 17 | She puts her **coffee cup** on the counter | YOLO sees `cup` (track #4) | `object_detected {cup, 4}` → `load_content {playlist "Study Focus", tint focus}` | **R12**: Study Focus opens with a **warm coffee tint**. On the tracking card's camera view, a **3D vinyl record** spins above the cup with the song title on its label (AR). It follows the cup when she slides it. |
| 18 | She draws a circle in the air **with the cup** | The cup's tracked path, **$1** → `circle` | `object_gesture {cup, circle}` → `{action: "play_pause"}` | **R16**: the music pauses and the AR record stops spinning. Another circle resumes it. |
| 19 | She smiles at a song she loves | Expression **happy** for 5 s | `emotion_changed {happy}` → theme tint `happy`; after 5 s → **Create** | **R13**: a golden glow. **R13-C**: "😊 Added to Happy Moments · ✊ Undo" — the playlist is **created** the first time, then the song is added. |
| 20 | A song comes on that annoys her; she frowns and skips it | Expression **angry**, then 👉, then 👍 | `emotion_changed {angry}`, `gesture_detected {thumb_right}` → `{action: "next_track", confirm …}` | **R13**: calming green tint. **R13-D**: "Remove this song from Study Focus? 👍 Remove · ✊ Keep it". She shows 👍 and the song is **deleted** from the playlist (✊ within 3 s would bring it back). |
| 21 | Hands busy kneading, she **looks** at the *Chill* tile and gives a 👍 with a floured thumb | Gaze dwell 0.8 s on the tile, then 👍 | `gaze_point` ×15 Hz (UI), `gesture_detected {thumb_up}` → `{action: "select"}` | **R14**: the tile she looks at grows and the highlight jumps to it; 👍 opens it. Her looks are added to the **gaze heatmap** (`/heatmap`). |
| 22 | Her grandfather Karim (not registered) sits down after she leaves | **Unknown face**, estimated male, senior | `face_identified {unknown, male, senior}` → `load_content {home, guest, theme {morning, male, scale 1.25}}` | **R11 + R15**: Guest Home in a **blue accent** with **25 % bigger text and buttons**. |
| 23 | Karim's phone rings; he holds it up | YOLO sees `cell phone` for 2 s | `object_detected {cell phone}` → `{action: "pause"}` | **R12**: "Phone call? Paused." |
| 24 | Karim leaves | No face for 20 s | `face_lost {unknown}` → **Delete** guest data → `load_content {users}` | **R11b**: the guest's temporary data is **deleted**; back to "Who's listening?". |
| 25 | That evening Nour renames her mix | Library → playlist → **Rename**, on-screen keyboard | REST `PATCH /users/U2/playlists/…` | **Update**. At 18:00 the context module had already renamed "Daily Mix 1" to **"Evening Mix"** and refilled it with calm songs (**R8-U**), as the theme turned evening. |

### Phase IV rubric coverage

| Rubric item (Phase IV sheet) | Shown in step(s) |
|---|---|
| CRUD content based on the context | 19 (Create), 16–17 & 21 (Read), 25 (Update), 20 & 24 (Delete) |
| Applying context awareness service from the scenario | 16–25 (every row names its rule) |
| Display AR object | 17–18 |
| Object detection & tracking using YOLO | 17, 18, 23 |
| Action recognition using $1 for objects and skeleton | 18 (object path); Maestro mode steps 7–9 now use $1 on the fingertip skeleton path |
| Capture user ID using face identification | 16, 22 |
| Facial expression + adaptive interface | 19, 20 |
| Gaze tracking heatmap + adaptive interface | 21 (and `/heatmap`) |
| Record experiments / ANOVA | [experiment/protocol.md](experiment/protocol.md) |
| Heuristic evaluation | [heuristic-evaluation.md](heuristic-evaluation.md) |
