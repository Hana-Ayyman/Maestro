# Maestro: heuristic evaluation (Phase IV)

**Rubric item:** *Analysis the Heuristic Evaluation based on your App* (1 pt).
**Method:** Nielsen's 10 usability heuristics (Nielsen, 1994), applied to the running Phase IV app: every screen in `/gallery`, the context themes (#23–#25), and the live flows (face sign-in, objects, emotion, gaze, experiment). Each problem is rated on Nielsen's severity scale:

| Severity | Meaning |
|---|---|
| 0 | Not a usability problem |
| 1 | Cosmetic: fix if there is time |
| 2 | Minor: low priority |
| 3 | Major: important to fix, high priority |
| 4 | Catastrophe: must fix before release |

**Evaluators.** Nielsen recommends 3–5 evaluators who work alone and then merge their lists.
- **Evaluator 1:** a Claude-assisted walkthrough of the app (this pass, 15 Dec 2026). **The team must check it.**
- **Evaluators 2 and 3:** teammates, using the template in §4, before the results are merged in §5.

Screenshots are in [`heuristic-evaluation/`](heuristic-evaluation/). They were taken at the app's own 1440×900 stage size.

---

## 1. The ten heuristics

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

---

## 2. Findings (Evaluator 1)

| # | Heuristic | Where | Problem (evidence) | Severity | Fix | Status |
|---|---|---|---|---|---|---|
| F1 | **H5**, H3 | Now Playing, rule R13-D | A skip within 10 s of an angry face **removed the song from its playlist silently**. The only way back was a 3 s undo toast, and the deletion came from an *inferred* emotion, which can be wrong. Evidence: [before](heuristic-evaluation/before-frown-skip-deletes.jpg). | **3** | The context now **proposes** the removal; a 👍 / ✊ dialog asks first, as Phase 1 requires for anything destructive. It closes by itself after 8 s. The deletion is still context-triggered (the Delete in CRUD by context), but the user confirms it. Evidence: [after](heuristic-evaluation/after-frown-skip-asks.jpg). | **Fixed** |
| F2 | **H4**, H1 | Help, afternoon (light) theme | Two key phrases in the gesture guide's *Context* box were **invisible**: white text (`#fff`) on the light afternoon theme's white panel ("📶 ___ signs you in"). Evidence: [before](heuristic-evaluation/before-help-light-theme.jpg). | **3** | All text uses the theme's text colour. Theme colours live only in `ui/src/config/themes.ts`. Evidence: [after](heuristic-evaluation/after-help-light-theme.jpg). | **Fixed** |
| F3 | H4 | Help, light theme | The "Gesture guide" title used the light theme's dark text on the help's 95 % black layer, so it nearly disappeared. | 2 | The header uses fixed light colours, because the layer behind it is always dark. | **Fixed** |
| F4 | **H10** | Help | The gesture guide described Phase II only. Face sign-in, the cup / bottle / phone, drawing with an object, mood tints and gaze were nowhere in the app. | 2 | The *Context* box lists every Phase IV input in one line each ([after](heuristic-evaluation/after-help-light-theme.jpg)). | **Fixed** |
| F5 | H4 | Now Playing + any dialog | 👍 means *like* on Now Playing but *confirm* in a dialog. A dialog opened over Now Playing (F1) would have *liked* the song instead of answering. | 2 | While a dialog is open, 👍 / ✓ always answers the dialog (`controller.ts`). | **Fixed** |
| F6 | **H1** | Tracking card | With the backend off, edits fell back to the in-browser data and **vanished on reload with no warning**. | 2 | The tracking card's status line adds "· changes not saved" whenever the backend is unreachable ([visible here](heuristic-evaluation/after-frown-skip-asks.jpg), top right). | **Fixed** |
| F7 | H1 | Tracking card | Nothing said whether gaze was working. An uncalibrated user looked at tiles and nothing happened. | 2 | A tag shows "👀 Gaze on", "👀 Gaze lost" or "👀 Calibrate gaze" while the camera module is connected. | **Fixed** |
| F8 | H1, H9 | Object rule R12 | Putting a cup down **switched the screen to Study Focus with no explanation** from the Python context module (the browser stand-in had one). | 2 | The context sends "☕ Cup seen: Study Focus" with the change, and the theme badge names the tint. | **Fixed** |
| F9 | H2, H6 | "Who's listening?" | The prompt said only "Your phone signs you in", but Phase IV also signs you in by face. | 1 | "Look at the camera or bring your phone to sign in…" | **Fixed** |
| F10 | **H3** | Context rules R12, R13 | Mood tints, object shortcuts and Happy Moments act **automatically**, and there is no way to turn camera context off (for example when you don't want your expression to change anything). Each action can be undone, but the behaviour itself can't be switched off. | 2 | Proposed: a "camera context off" toggle on the Help screen and in the context module. | Open (future work) |
| F11 | H9 | Unknown face (R11) | An unrecognised person becomes a themed guest, but nothing tells them how to be recognised next time. | 2 | Proposed: the guest toast adds "Ask the owner to enroll your face". | Open |
| F12 | H8 | Stage | With a tint, the theme badge, the gaze dot, a toast and the experiment strip all showing, the lower-left of the stage gets busy. | 1 | Accepted for now. The badge is small and in a corner; the gaze dot can be hidden outside calibration checks. | Open |
| F13 | H6 | Hint strip | The hint strip shows gestures only, not object or gaze inputs. | 1 | Covered by F4 (Help). A per-screen "👀 look + 👍" chip in gaze mode is a possible addition. | Open |

**What works well (no problem, severity 0):**
- **H4:** gesture feedback stays purple `#7C5CFF` in every context theme, so a recognised gesture always looks the same.
- **H3:** every data change has a 3 s ✊ undo.
- **H7:** four ways to control the app (hand poses, Maestro air gestures, gaze, objects).
- **H1:** the theme badge says *why* the screen looks the way it does (time, gender, mood or object).

---

## 3. Analysis

**By heuristic.**

| Heuristic | Findings | Highest severity | Open after fixes |
|---|---|---|---|
| H1 Visibility of system status | F2, F6, F7, F8, F9 | 3 | 0 |
| H3 User control and freedom | F1, F10 | 3 | 1 (F10) |
| H4 Consistency and standards | F2, F3, F5 | 3 | 0 |
| H5 Error prevention | F1 | 3 | 0 |
| H6 Recognition rather than recall | F9, F13 | 1 | 1 |
| H8 Aesthetic and minimalist design | F12 | 1 | 1 |
| H9 Error recovery | F8, F11 | 2 | 1 |
| H10 Help and documentation | F4 | 2 | 0 |
| H2, H7 | (F9) | 1 | 0 |

**What the evaluation shows.**
1. **Context awareness creates a new kind of usability risk.** Phase IV makes Maestro act on what it *infers*: your face, mood, objects and gaze. The two severity-3 problems both came from that. One was an inferred emotion deleting data (F1); the other was a theme the team did not test against old components (F2). The principle we applied: **context may suggest, change the look, and open content; it must ask before it destroys** (F1 fix).
2. **Themes need contrast checks on every screen, not only the main ones.** The light afternoon theme exposed two hard-coded colours (F2, F3). All theme colours now live in one file, and overlays on a dark layer use fixed light text.
3. **Visibility of status matters more with more sensors.** Each new input needs a visible state, or the user can't tell "not seen" from "not supported". That covers gaze (F7), backend persistence (F6) and why a screen changed (F8).
4. **What remains open is about control (F10) and onboarding (F11)**, both severity 2. They are listed as future work in the report.

**Severity ≥ 3 fixed:** 2 of 2. **Severity 2 fixed:** 6 of 8. **Total fixed:** 9 of 13.

---

## 4. Template for evaluators 2 and 3

Work alone, on the running app (`start-maestro.bat`, or `cd ui && npm run dev` with the Dev Simulator). Go through: sign in (phone, face, profile), Home in each theme (`/gallery` #23–#25), Now Playing, a playlist, Add to playlist, Rename, Delete + undo, Search, Help, `/calibrate`, `/heatmap`.

| # | Heuristic (H1–H10) | Where | Problem (what you saw) | Severity 0–4 | Suggested fix |
|---|---|---|---|---|---|
| 1 | | | | | |
| 2 | | | | | |
| 3 | | | | | |

Evaluator: ______________  Date: __________

---

## 5. Merged results (fill in after evaluators 2 and 3)

For each problem found by anyone: the severity each evaluator gave, and the mean.

| Problem | E1 | E2 | E3 | Mean severity | Status |
|---|---|---|---|---|---|
| F1 Frown-skip deleted silently | 3 | | | | Fixed |
| F2 Invisible text, light theme | 3 | | | | Fixed |
| F10 No way to turn camera context off | 2 | | | | Open |
| (problems found only by E2 / E3) | | | | | |

**Reference.** Nielsen, J. (1994). *Heuristic evaluation.* In J. Nielsen & R. L. Mack (Eds.), *Usability Inspection Methods* (pp. 25–62). Wiley.
