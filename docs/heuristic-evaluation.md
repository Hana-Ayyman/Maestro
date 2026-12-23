# Maestro: heuristic evaluation (Phase IV)

**Rubric item:** *Analysis the Heuristic Evaluation based on your App* (1 pt).
**Method:** the course's heuristic evaluation (Lecture 11): **Nielsen's 10 usability heuristics** (Nielsen, 1994), plus the lecture's four AI UX heuristics, because Maestro acts on what AI models infer. For the AR and body-controlled part we add the eight VR / AR heuristics and the VR-HWI index from the *VR (AR, XR) Heuristics* lecture (after Zwoliński, 2026). They were applied to the Phase IV app: every screen in `/gallery`, the context themes (#23–#25), and the live flows (face sign-in, objects, emotion, gaze, experiment). Each problem is rated on the 0–4 severity scale, as in the lectures:

| Severity | Meaning |
|---|---|
| 0 | No issue |
| 1 | Cosmetic: fix if there is time |
| 2 | Minor: low priority |
| 3 | Major: important to fix, high priority |
| 4 | Catastrophe: must fix before release |

**Steps (Lecture 11):** 3–5 evaluators → each reviews alone, in a separate template → combine all sheets in one table with **mean severity** and **frequency** (how many evaluators found it; duplicates are counted, not removed) → fix the 4s and 3s first. Observing real users is the job of the [experiment](experiment/protocol.md).

**Evaluators.** 3–5 people who work alone and then merge their lists.
- **Evaluator 1:** a Claude-assisted walkthrough of the app (HE-01–HE-13 on the running app, 15 Dec 2026; HE-14–HE-24 on 23 Dec 2026 from the code, the AR guide and a test picture, **not** from live use with printed cards). **The team must check it.**
- **Evaluators 2 and 3:** teammates, each filling in a copy of the [evaluator form](heuristic-evaluation/evaluator-form.md), before the results are merged in §5.

Screenshots are in [`heuristic-evaluation/`](heuristic-evaluation/). They were taken at the app's own 1440×900 stage size.

---

## 1. The heuristics

### 1a. Nielsen's ten (Lecture 11)

| # | Heuristic | What it means for a touch-free player |
|---|---|---|
| H1 | Visibility of system status | The user always knows what Maestro saw (gesture, face, object, emotion, gaze) and what it is doing |
| H2 | Match between system and the real world | Familiar words and metaphors: a record, a cup of coffee, a thumbs-up |
| H3 | User control and freedom | Undo, cancel and a way out of anything the context does on its own |
| H4 | Consistency and standards | One gesture means one thing; colours mean the same thing everywhere |
| H5 | Error prevention | Destructive actions are never silent or triggered by accident |
| H6 | Recognition rather than recall | The gestures available on this screen are shown, not memorised |
| H7 | Flexibility and efficiency of use | Several ways in (hand, Maestro, gaze, objects); shortcuts for experts |
| H8 | Aesthetic and minimalist design | Context feedback doesn't crowd the screen |
| H9 | Help users recognise, diagnose and recover from errors | Plain messages that say what happened and what to do |
| H10 | Help and documentation | The gesture guide explains everything the app reacts to |

### 1b. The four AI UX heuristics (Lecture 11)

| # | Heuristic | Check | Answer for Maestro |
|---|---|---|---|
| A1 | Transparency and expectation management | Does the user understand the system's limits before using it? Can they see where a result came from? | **Partly.** The theme badge and toasts name the cause (“☕ Cup seen”), but first use doesn't say what is read or that it can be wrong (HE-24) |
| A2 | Human agency and control | Can the user override or stop the AI easily? | **Partly.** Changes can be undone with ✊, and deleting asks first (HE-01), but camera context can't be turned off (HE-10) |
| A3 | Contextual adaptation and continuous feedback | Does it adapt and keep the user informed? What happens when it makes a mistake? | **Partly.** Gaze has a live status (HE-07); a lost AR card and an unknown face are not explained (HE-11, HE-21) |
| A4 | Safety, privacy and bias prevention | Is personal data protected, and are unfair guesses avoided? | **No.** Face data stays on the computer and can be removed, but guests' gender is guessed and shown (HE-23) |

### 1c. The eight VR / AR heuristics (VR lecture)

| # | Heuristic | What it means for Maestro |
|---|---|---|
| V1 | Perceptual consistency | AR objects sit still on their card and move, sound and read as expected; colours stay readable in every theme |
| V2 | Spatial orientation and navigation | The user knows where they are in the app, and where the AR object is relative to their hands |
| V3 | Interaction naturalness | Gestures feel like the action they cause; objects suggest what they do |
| V4 | Embodiment and agency | The body's movement gets an immediate response, and the system never takes over |
| V5 | Comfort and safety | No tired arms, no sudden motion, no need to come closer or stretch |
| V6 | Cognitive load | Attention goes to what matters, with few competing signals |
| V7 | Transparency and feedback | Every reaction is visible or audible, and says why it happened |
| V8 | Learning and adaptation support | People can learn by doing, and find every input |

---

## 2. Findings (Evaluator 1)

H, A and V are the heuristics in §1. The first H is the main one. Each problem has one V: the one it breaks most.

| # | Nielsen | AI | VR / AR | Where | Problem (evidence) | Severity | Fix | Status |
|---|---|---|---|---|---|---|---|---|
| HE-01 | H5, H3 | A2 | V4 | Now Playing, rule R13-D | A skip within 10 s of an angry face **removed the song from its playlist silently**. The only way back was a 3 s undo toast, and the deletion came from an *inferred* emotion, which can be wrong. Evidence: [before](heuristic-evaluation/before-frown-skip-deletes.jpg). | 3 | The context now **proposes** the removal; a 👍 / ✊ dialog asks first, as Phase 1 requires for anything destructive. It closes by itself after 8 s. The deletion is still context-triggered (the Delete in CRUD by context), but the user confirms it. Evidence: [after](heuristic-evaluation/after-frown-skip-asks.jpg). | **Fixed** |
| HE-02 | H4, H1 | – | V1 | Help, afternoon (light) theme | Two key phrases in the gesture guide's *Context* box were **invisible**: white text (`#fff`) on the light afternoon theme's white panel ("📶 ___ signs you in"). Evidence: [before](heuristic-evaluation/before-help-light-theme.jpg). | 3 | All text uses the theme's text colour. Theme colours live only in `ui/src/config/themes.ts`. Evidence: [after](heuristic-evaluation/after-help-light-theme.jpg). | **Fixed** |
| HE-03 | H4 | – | V1 | Help, light theme | The "Gesture guide" title used the light theme's dark text on the help's 95 % black layer, so it nearly disappeared. | 2 | The header uses fixed light colours, because the layer behind it is always dark. | **Fixed** |
| HE-04 | H10 | – | V8 | Help | The gesture guide described Phase II only. Face sign-in, the cup / bottle / phone, drawing with an object, mood tints and gaze were nowhere in the app. | 2 | The *Context* box lists every Phase IV input in one line each ([after](heuristic-evaluation/after-help-light-theme.jpg)). | **Fixed** |
| HE-05 | H4 | – | V3 | Now Playing + any dialog | 👍 means *like* on Now Playing but *confirm* in a dialog. A dialog opened over Now Playing (HE-01) would have *liked* the song instead of answering. | 2 | While a dialog is open, 👍 / ✓ always answers the dialog (`controller.ts`). | **Fixed** |
| HE-06 | H1 | – | V7 | Tracking card | With the backend off, edits fell back to the in-browser data and **vanished on reload with no warning**. | 2 | The tracking card's status line adds "· changes not saved" whenever the backend is unreachable ([visible here](heuristic-evaluation/after-frown-skip-asks.jpg), top right). | **Fixed** |
| HE-07 | H1 | A3 | V7 | Tracking card | Nothing said whether gaze was working. An uncalibrated user looked at tiles and nothing happened. | 2 | A tag shows "👀 Gaze on", "👀 Gaze lost" or "👀 Calibrate gaze" while the camera module is connected. | **Fixed** |
| HE-08 | H1, H9 | A1 | V7 | Object rule R12 | Putting a cup down **switched the screen to Study Focus with no explanation** from the Python context module (the browser stand-in had one). | 2 | The context sends "☕ Cup seen: Study Focus" with the change, and the theme badge names the tint. | **Fixed** |
| HE-09 | H2, H6 | – | V8 | "Who's listening?" | The prompt said only "Your phone signs you in", but Phase IV also signs you in by face. | 1 | "Look at the camera or bring your phone to sign in…" | **Fixed** |
| HE-10 | H3 | A2 | V4 | Context rules R12, R13 | Mood tints, object shortcuts and Happy Moments act **automatically**, and there is no way to turn camera context off (for example when you don't want your expression to change anything). Each action can be undone, but the behaviour itself can't be switched off. | 2 | Proposed: a "camera context off" toggle on the Help screen and in the context module. | Open (future work) |
| HE-11 | H9 | A3 | V8 | Unknown face (R11) | An unrecognised person becomes a themed guest, but nothing tells them how to be recognised next time. | 2 | Proposed: the guest toast adds "Ask the owner to enroll your face". | Open |
| HE-12 | H8 | – | V6 | Stage | With a tint, the theme badge, the gaze dot, a toast and the experiment strip all showing, the lower-left of the stage gets busy. | 1 | Accepted for now. The badge is small and in a corner; the gaze dot can be hidden outside calibration checks. | Open |
| HE-13 | H6 | – | V8 | Hint strip | The hint strip shows gestures only, not object or gaze inputs. | 1 | Covered by HE-04 (Help). A per-screen "👀 look + 👍" chip in gaze mode is a possible addition. | Open |
| HE-14 | H2 | – | V1 | AR record, camera card | The song title on the record's label reads **mirrored**, because the camera card is a mirror view. Evidence: `unity/README.md`, *At the demo*. | 2 | Proposed: Flip only the label text before the overlay is sent, so it reads correctly after mirroring. | Open |
| HE-15 | H2 | – | V1 | AR speaker | The cone pulses at a fixed 2 beats a second whatever song plays, so what you see and hear don't match. Evidence: `MaestroAR.cs`, `Update()`. | 1 | Proposed: Drive the pulse from the song's tempo or loudness. | Open |
| HE-16 | H1 | – | V2 | AR objects, camera card | The objects appear only in the small camera card in the corner of the app, not where the user's hands and printed card are. The user has to look away from the card to see its object. | 2 | Proposed: Enlarge the camera card while a card is tracked. | Open |
| HE-17 | H5 | – | V3 | Holding an AR card | A card resting on an open palm can be read as the ✋ pose, so showing the object **plays or pauses the music by accident**. Evidence: `unity/README.md`, *At the demo*. | 2 | Proposed: Ignore ✋ while a card is tracked. | Open |
| HE-18 | H2 | – | V3 | AR record and speaker | A record and a speaker look like things you can operate, but they only display the play state. Touching or turning them does nothing. | 1 | Proposed: Let one action work on the object, for example covering the record to pause. | Open |
| HE-19 | H1 | – | V4 | AR record | The scene asks Maestro for the play state every 0.5 s, so the record can start or stop up to about half a second after the music. Evidence: `PollSeconds` in `MaestroAR.cs`. | 1 | Proposed: Poll faster, or push the change to the scene. | Open |
| HE-20 | H7 | – | V5 | All hand control | Each command needs a raised arm and a 0.5–1 s hold, and every task takes several. Long use can tire the arm. Gaze shortens moving around, but selecting still needs 👍. | 2 | Proposed: Suggest gaze mode after many gestures in a row. **Confirm with the experiment participants.** | Open |
| HE-21 | H1, H9 | A3 | V7 | AR card lost | When a card tilts too far or leaves the view, its object just vanishes. Nothing says that tracking was lost or what to do. The camera card has a status for gaze but none for AR. | 2 | Proposed: Add a tag such as “💿 Card seen” / “💿 Card lost: tilt it towards the camera”. | Open |
| HE-22 | H10 | – | V8 | Help | The gesture guide never mentions the AR cards, so a new user can't discover them. Evidence: `ui/src/overlays/Help.tsx`. | 2 | Proposed: One line in the *Context* box: “💿 Show the record or speaker card to the camera”. | Open |
| HE-23 | H1, H3 | A4, A1 | V7 | Guest theme (R11) and theme badge | For an unknown face, the app **guesses the person's gender from the camera**, recolours the screen for it and shows ♀ or ♂ as if it were a fact. A wrong guess misgenders the person in front of others, and nothing on screen lets them correct it. The module does mark the guess (`estimated`), but the interface never uses that. Evidence: `ThemeLayer.tsx`. | 3 | Proposed: Guests get the neutral accent; only a profile's own setting picks the female or male theme. | Open |
| HE-24 | H10, H1 | A1, A4 | V7 | First use | Set up says that face data stays on this computer, but nothing says that expressions are read, that gaze points are **stored** for the heatmap, or that these readings can be wrong. | 2 | Proposed: One short notice at first sign-in: what the camera reads, what is kept, and that it can be wrong. | Open |

**What works well (no problem, severity 0):**
- **V5:** the AR is a camera picture on a screen. There is no headset, no moving viewpoint and no locomotion, so the main causes of cybersickness are absent. Animations also stop when the system asks for reduced motion.
- **V1:** each AR object is attached to its printed card, so it moves, tilts and scales with it, and goes away with it.
- **V7:** actions are both seen (gesture flash, toast) and heard (click, tick, chime, warning tone).
- **H4:** gesture feedback stays purple `#7C5CFF` in every context theme, so a recognised gesture always looks the same.
- **H3:** every data change has a 3 s ✊ undo.
- **H7:** four ways to control the app (hand poses, Maestro air gestures, gaze, objects).
- **H1:** the theme badge says *why* the screen looks the way it does (time, gender, mood or object).

---

## 3. Analysis

**By Nielsen heuristic.** A problem that breaks two heuristics is counted in both.

| Heuristic | Problems | Highest severity | Still open |
|---|---|---|---|
| H1 Visibility of system status | HE-02, HE-06, HE-07, HE-08, HE-16, HE-19, HE-21, HE-23, HE-24 | 3 | HE-16, HE-19, HE-21, HE-23, HE-24 |
| H2 Match between system and the real world | HE-09, HE-14, HE-15, HE-18 | 2 | HE-14, HE-15, HE-18 |
| H3 User control and freedom | HE-01, HE-10, HE-23 | 3 | HE-10, HE-23 |
| H4 Consistency and standards | HE-02, HE-03, HE-05 | 3 | – |
| H5 Error prevention | HE-01, HE-17 | 3 | HE-17 |
| H6 Recognition rather than recall | HE-09, HE-13 | 1 | HE-13 |
| H7 Flexibility and efficiency of use | HE-20 | 2 | HE-20 |
| H8 Aesthetic and minimalist design | HE-12 | 1 | HE-12 |
| H9 Error recognition and recovery | HE-08, HE-11, HE-21 | 2 | HE-11, HE-21 |
| H10 Help and documentation | HE-04, HE-22, HE-24 | 2 | HE-22, HE-24 |

**By VR / AR heuristic, with the VR-Heuristic Weighted Index (VR-HWI).**

VR-HWI = Σ wᵢ · sᵢ, from 0 (critical) to 100 (no issue). The lecture does not give the weights or how to normalise, so these are our choices: wᵢ is the importance for a touch-free player (the weights add up to 1), and sᵢ = 100 × (1 − severity ÷ 4), using the **worst** problem in that heuristic. This is strict on purpose: one major problem can spoil an experience.

| Heuristic | Problems | Weight wᵢ | Why this weight | Worst severity, all | s, all | Worst severity, still open | s, open |
|---|---|---|---|---|---|---|---|
| V1 Perceptual consistency | HE-02, HE-03, HE-14, HE-15 | 0.10 | The AR is a small part of the app | 3 | 25 | 2 | 50 |
| V2 Spatial orientation and navigation | HE-16 | 0.05 | One flat screen, nothing to walk through | 2 | 50 | 2 | 50 |
| V3 Interaction naturalness | HE-05, HE-17, HE-18 | 0.15 | Gestures are the only input | 2 | 50 | 2 | 50 |
| V4 Embodiment and agency | HE-01, HE-10, HE-19 | 0.20 | The system acts on what it infers | 3 | 25 | 2 | 50 |
| V5 Comfort and safety | HE-20 | 0.10 | Seated, short sessions | 2 | 50 | 2 | 50 |
| V6 Cognitive load | HE-12 | 0.10 | Used while doing something else | 1 | 75 | 1 | 75 |
| V7 Transparency and feedback | HE-06, HE-07, HE-08, HE-21, HE-23, HE-24 | 0.20 | No touch, so feedback is all the user has | 3 | 25 | 3 | 25 |
| V8 Learning and adaptation support | HE-04, HE-09, HE-11, HE-13, HE-22 | 0.10 | Gestures must be learned once | 2 | 50 | 2 | 50 |
| **VR-HWI** | 24 | 1.00 | | | **40.0** | | **47.5** |

The fixes so far raise the index from 40.0 to 47.5. **This is provisional: one evaluator.** The final value uses the mean severities from §5. One open problem is major (HE-23); most other heuristics still have one of severity 2.

**What the evaluation shows.**
1. **Context awareness creates a new kind of usability risk.** Phase IV makes Maestro act on what it *infers*: your face, mood, objects and gaze. All three severity-3 problems came with that. One was an inferred emotion deleting data (HE-01), one was a context theme the team did not test against old components (HE-02), and one is a guest's gender guessed from their face (HE-23, still open). The principle we applied: **context may suggest, change the look, and open content; it must ask before it destroys** (HE-01 fix).
2. **Themes need contrast checks on every screen, not only the main ones.** The light afternoon theme exposed two hard-coded colours (HE-02, HE-03). All theme colours now live in one file, and overlays on a dark layer use fixed light text.
3. **Visibility of status matters more with more sensors.** Each new input needs a visible state, or the user can't tell "not seen" from "not supported". That covers gaze (HE-07), backend persistence (HE-06) and why a screen changed (HE-08).
4. **On the screen, what remains open is about AI guesses:** guessing gender (HE-23, fix first), no off switch (HE-10), and not telling people what is read (HE-24) or how to be recognised (HE-11).
5. **The AR part is stable but passive and unexplained.** The VR / AR heuristics brought this out: the objects stay on their cards (V1), but users can't discover them (HE-22), aren't told when tracking fails (HE-21), and can trigger ✋ just by holding a card (HE-17). These three are the best next fixes.

**Severity ≥ 3 fixed:** 2 of 3. **Severity 2 fixed:** 6 of 15. **Total fixed:** 9 of 24.

---

## 4. Evaluators 2 and 3

Each evaluator copies [`heuristic-evaluation/evaluator-form.md`](heuristic-evaluation/evaluator-form.md) and fills it in **before reading §2**, so that their findings are independent.

---

## 5. Merged results (fill in after evaluators 2 and 3)

The lecture's consolidated table, sorted by severity. **Frequency** is how many evaluators found the problem on their own. In the merge, an evaluator who missed a problem still rates it, but does not add to its frequency. Then sort again and recompute the VR-HWI in §3 from the mean severities.

| Issue ID | Screen | Heuristic violated | Problem | E1 | E2 | E3 | Mean severity (0–4) | Frequency | Recommendation |
|---|---|---|---|---|---|---|---|---|---|
| HE-23 | Guest theme (R11) and theme badge | H1 Visibility of system status | A guest's gender is guessed and shown as fact | 3 | | | | 1 of 1 | Guests get the neutral accent; only a profile's own setting picks the female or male theme. |
| HE-01 | Now Playing, rule R13-D | H5 Error prevention | Frown-skip deleted silently | 3 | | | | 1 of 1 | Done (§2) |
| HE-02 | Help, afternoon (light) theme | H4 Consistency and standards | Invisible text, light theme | 3 | | | | 1 of 1 | Done (§2) |
| HE-10 | Context rules R12, R13 | H3 User control and freedom | No way to turn camera context off | 2 | | | | 1 of 1 | A "camera context off" toggle on the Help screen and in the context module. |
| HE-11 | Unknown face (R11) | H9 Error recognition and recovery | Unknown face not told how to enroll | 2 | | | | 1 of 1 | The guest toast adds "Ask the owner to enroll your face". |
| HE-14 | AR record, camera card | H2 Match between system and the real world | Mirrored song title | 2 | | | | 1 of 1 | Flip only the label text before the overlay is sent, so it reads correctly after mirroring. |
| HE-16 | AR objects, camera card | H1 Visibility of system status | AR only in the corner card | 2 | | | | 1 of 1 | Enlarge the camera card while a card is tracked. |
| HE-17 | Holding an AR card | H5 Error prevention | Holding a card triggers ✋ | 2 | | | | 1 of 1 | Ignore ✋ while a card is tracked. |
| HE-20 | All hand control | H7 Flexibility and efficiency of use | Arm fatigue | 2 | | | | 1 of 1 | Suggest gaze mode after many gestures in a row. **Confirm with the experiment participants.** |
| HE-21 | AR card lost | H1 Visibility of system status | Lost card not explained | 2 | | | | 1 of 1 | Add a tag such as “💿 Card seen” / “💿 Card lost: tilt it towards the camera”. |
| HE-22 | Help | H10 Help and documentation | AR cards missing from Help | 2 | | | | 1 of 1 | One line in the *Context* box: “💿 Show the record or speaker card to the camera”. |
| HE-24 | First use | H10 Help and documentation | Not told what the camera reads and keeps | 2 | | | | 1 of 1 | One short notice at first sign-in: what the camera reads, what is kept, and that it can be wrong. |
| HE-03 | Help, light theme | H4 Consistency and standards | Help title contrast | 2 | | | | 1 of 1 | Done (§2) |
| HE-04 | Help | H10 Help and documentation | Help described Phase II only | 2 | | | | 1 of 1 | Done (§2) |
| HE-05 | Now Playing + any dialog | H4 Consistency and standards | 👍 liked instead of confirming | 2 | | | | 1 of 1 | Done (§2) |
| HE-06 | Tracking card | H1 Visibility of system status | Unsaved changes not announced | 2 | | | | 1 of 1 | Done (§2) |
| HE-07 | Tracking card | H1 Visibility of system status | Gaze state not shown | 2 | | | | 1 of 1 | Done (§2) |
| HE-08 | Object rule R12 | H1 Visibility of system status | Cup changed the screen unexplained | 2 | | | | 1 of 1 | Done (§2) |
| HE-12 | Stage | H8 Aesthetic and minimalist design | Busy lower-left corner | 1 | | | | 1 of 1 | Accepted for now. The badge is small and in a corner; the gaze dot can be hidden outside calibration checks. |
| HE-13 | Hint strip | H6 Recognition rather than recall | Hint strip shows gestures only | 1 | | | | 1 of 1 | Covered by HE-04 (Help). A per-screen "👀 look + 👍" chip in gaze mode is a possible addition. |
| HE-15 | AR speaker | H2 Match between system and the real world | Pulse ignores the song | 1 | | | | 1 of 1 | Drive the pulse from the song's tempo or loudness. |
| HE-18 | AR record and speaker | H2 Match between system and the real world | AR objects can't be operated | 1 | | | | 1 of 1 | Let one action work on the object, for example covering the record to pause. |
| HE-19 | AR record | H1 Visibility of system status | Record reacts late | 1 | | | | 1 of 1 | Poll faster, or push the change to the scene. |
| HE-09 | "Who's listening?" | H2 Match between system and the real world | Prompt left out face sign-in | 1 | | | | 1 of 1 | Done (§2) |
| (found only by E2 / E3) | | | | | | | | | |

**References.**
- Zwoliński, G. (2026). *VR heuristics.* In *Virtual Reality Experience Design Handbook: Heuristics, Patterns, and Practices for Immersive Applications* (ch. 13). https://doi.org/10.1201/9781003787495-18
- Course lectures: Lec 11 *Evaluation & Usability Benchmarking* (Prof. Eman Karam); *VR (AR, XR) Heuristics.*
- Nielsen, J. (1994). *Heuristic evaluation.* In J. Nielsen & R. L. Mack (Eds.), *Usability Inspection Methods* (pp. 25–62). Wiley.
