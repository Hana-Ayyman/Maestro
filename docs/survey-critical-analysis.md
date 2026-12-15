# Survey & Critical Analysis: Phase II (Adel)

**Rubric item:** *Survey & Critical Analysis* (1 pt).

Phase 1 (§4 of the Phase 1 report) surveyed people **before Maestro existed**: would a hands-free music app solve a real problem, and what would stop people using it? Phase II has a working prototype, so this document:

1. recaps the Phase 1 survey and what it left open (§1),
2. presents a **new Phase II survey** that people fill in **right after trying Maestro** (§2), with the reason for every question,
3. critiques the new survey's own limitations (§3),
4. says plainly what has and has not been collected (§4),
5. compares Maestro with existing products and research (§5),
6. critically analyses Maestro Phase II (§6–§8).

---

## 1. The Phase 1 survey, in short

- **Instrument:** the Google Form "Maestro: Gesture-Controlled Music App, User Research Survey", 12 questions in 4 sections (Phase 1 report §4.2).
- **What it measured:** whether busy hands make music apps annoying (Q3), which gesture feels natural for each action (Q7), which concerns would block adoption (Q8: privacy, misreading, fatigue, self-consciousness), and likely adoption (Q9).
- **Its own critique** (Phase 1 §4.4): self-selection bias (mostly 18–24 students), leading wording ("hands-free", "annoying"), an asymmetric concern scale in Q8 (two of three options express concern), and social-desirability bias.
- **What it could not do:** every answer was about an *imagined* app. It cannot say whether the gestures Phase II actually built are easy, whether sign-in by phone works for people, or whether the context changes make sense. The Phase II survey is designed to answer exactly that.

## 2. The Phase II survey

### 2.1 Target users and purpose

**Target users.** The same groups as Phase 1: people who listen to music while their hands are busy (cooking, eating, exercising, studying), and people with limited hand mobility, for whom touch-free control is an accessibility need. They are represented by the personas Nour (busy hands) and Karim (61, arthritis, 1.5 m from the screen).

**Purpose.** Evaluate the real Phase II prototype:

- **Usability:** how easy each gesture is, how often Maestro does something unintended, and an overall usability score on a standard scale (SUS) [16].
- **The Phase II features:** sign-in by phone over Bluetooth, the context changes (time-of-day playlist, dimming when away, a second phone arriving), feedback, and the camera preview.
- **Comparison with Phase 1:** three questions keep Phase 1's exact wording (prior gesture experience, comfort with new technology, likely daily use), so the two surveys can be compared.

### 2.2 Procedure

Each participant tries Maestro for about 5 minutes, then fills in the form on their own.

1. **Consent.** "This is a student prototype. The camera image stays on this laptop and nothing is recorded. You can stop at any time." The form is anonymous.
2. **Tasks.** A team member reads each task aloud and does not demonstrate it. The tasks follow the scenario (`docs/scenario.md`):

| # | Task | Feature tested |
|---|---|---|
| T1 | Walk up to the laptop with the phone advertising your Maestro name, or pick your profile | Bluetooth sign-in |
| T2 | Open the suggested playlist and play it | Time-of-day content, select |
| T3 | Turn the volume down two steps | Point down, repeat while held |
| T4 | Skip to the next song | Thumb right |
| T5 | Like the song, then undo the like | Thumbs up, fist within 3 s |
| T6 | Switch to Maestro mode, skip a song with a swipe, switch back | Mode switch, DollarPy gestures |
| T7 | Step out of view for 15 s, then come back and resume | Presence context |

3. **Observer sheet.** While the participant works, the observer writes for each task: *done alone*, *done after a hint*, or *not done*, and counts unintended actions (something happened that the participant did not mean). This gives an objective record next to the self-reported answers.
4. **The form.** The participant fills it in away from the team (§3, demand effects).

### 2.3 The survey

| | |
|---|---|
| **Title** | Maestro: Phase II Try-out Survey |
| **Intro shown to respondents** | "You have just tried Maestro, a student HCI prototype for controlling music without touching a device. We want to find out what is hard or annoying about it, so critical answers are just as useful as positive ones. About 5 minutes, anonymous." |
| **Format** | Google Forms · 15 questions in 4 sections · anonymous · about 5 minutes |
| **Distribution** | Filled in on a separate device right after the try-out (§2.2) |

| # | Question | Type · Required | Answer choices |
|---|---|---|---|
| | **Section 1: About you** | | |
| Q1 | What is your age range? | Multiple choice · Yes | Under 18 · 18–24 · 25–34 · 35–44 · 45 or older |
| Q2 | Have you ever used a gesture- or motion-based interface? (e.g. Kinect, hand-tracking, AR/VR controllers) | Multiple choice · Yes | Yes · No |
| Q3 | How comfortable are you with trying new ways of interacting with technology? | Linear scale · Yes | 1 (Not comfortable at all) – 5 (Very comfortable) |
| | **Section 2: Gestures** | | |
| Q4 | How easy was each hand pose to perform so that Maestro recognised it? | Grid · Yes | Rows: Open palm (play / pause) · Thumb left / right (previous / next) · Point up / down (volume) · Thumbs up (select / like) · Fist (back / undo) · Love-you sign (switch mode). Columns: Very hard · Hard · Neither · Easy · Very easy · Didn't use |
| Q5 | How easy was each Maestro-mode gesture? | Grid · Yes | Rows: Swipe left / right · Swipe up / down · Circle · Tick ✓ · Z. Same columns as Q4 |
| Q6 | How often did Maestro do something you did not intend? | Multiple choice · Yes | Never · Rarely · Sometimes · Often · Very often |
| Q7 | How tired were your hand and arm by the end? | Linear scale · Yes | 1 (Not tired at all) – 5 (Very tired) |
| Q8 | Which mode would you use day to day? | Multiple choice · Yes | Hand mode · Maestro mode · Either · Neither |
| | **Section 3: Sign-in, context and feedback** | | |
| Q9 | How much do you agree with each statement? | Grid · Yes | Rows: (a) Signing in by having my phone nearby was easier than picking my profile. (b) When someone else's phone came near, I still felt in control of the music. (c) The playlist suggested for the time of day suited me. (d) I understood why the screen dimmed when I stepped away. (e) I could always tell whether Maestro had recognised my gesture. (f) The camera preview helped me understand what Maestro could see. Columns: Strongly disagree · Disagree · Neither · Agree · Strongly agree · Didn't see this |
| Q10 | How comfortable were you with the camera watching while you used Maestro? | Linear scale · Yes | 1 (Not comfortable at all) – 5 (Completely comfortable) |
| | **Section 4: Overall** | | |
| Q11 | System Usability Scale [16]: how much do you agree with each statement? | Grid · Yes | Rows: (1) I think that I would like to use Maestro frequently. (2) I found Maestro unnecessarily complex. (3) I thought Maestro was easy to use. (4) I think that I would need the support of a technical person to be able to use Maestro. (5) I found the various functions in Maestro were well integrated. (6) I thought there was too much inconsistency in Maestro. (7) I would imagine that most people would learn to use Maestro very quickly. (8) I found Maestro very cumbersome to use. (9) I felt very confident using Maestro. (10) I needed to learn a lot of things before I could get going with Maestro. Columns: Strongly disagree (1) – Strongly agree (5) |
| Q12 | When your hands are busy, compared with touching your phone, Maestro was… | Multiple choice · Yes | Much worse · Worse · About the same · Better · Much better |
| Q13 | How likely would you be to use a gesture-controlled music app in your daily life? | Linear scale · Yes | 1 (Very unlikely) – 5 (Very likely) |
| Q14 | What was the most frustrating moment? | Short text · No | Free text |
| Q15 | What one change would make you actually use Maestro? | Short text · No | Free text |

### 2.4 Question rationale

| # | What it measures | Why it belongs |
|---|---|---|
| Q1 | Age range | Shows how far the sample reaches beyond students. The top band is split (35–44, 45+) so Karim's group is visible. |
| Q2 | Prior gesture experience | Same wording as Phase 1 Q4. Separates first-time users, whose ratings carry the most novelty effect. |
| Q3 | Comfort with new technology | Same wording as Phase 1 Q6. Segments the sample when reading Q11–Q13. |
| Q4 | Ease of each hand pose | Finds the weakest pose directly. "Didn't use" avoids forcing a rating for a pose the participant never tried. |
| Q5 | Ease of each Maestro gesture | The DollarPy gestures are the riskiest technically (§6.1). Shows whether swipes are now easy and whether the tick and Z, the hardest shapes in the offline tests, are hard for people too. |
| Q6 | Unintended actions | The participant's view of the Midas-touch problem [11], Phase 1's "misreading" concern. Compared with the observer's count. |
| Q7 | Fatigue | Phase 1's fatigue concern, measured after real use. Tests whether fingertip tracking avoided the "gorilla arm" [6]. |
| Q8 | Preferred mode | Decides whether Maestro mode earns its place or is only a demo feature. |
| Q9a | Bluetooth sign-in | The main Phase II identity feature, against the alternative of choosing a profile. |
| Q9b | Control when a newcomer arrives | Rules R3–R4: the newcomer must not take over without a confirmation. |
| Q9c | Time-of-day suggestion | Rule R8. §6.7 predicts it is too coarse. |
| Q9d | Understanding the dimming | Rules R7a–c. An automatic change the user does not understand feels like a fault. |
| Q9e | Feedback | Phase 1's rule that every gesture is acknowledged quickly. |
| Q9f | Camera preview | New in Phase II. Tests whether seeing the skeleton helps people correct their gestures. |
| Q10 | Camera comfort | Phase 1's privacy concern, after the person has seen the camera in use. |
| Q11 | Overall usability (SUS) | A standard 10-item scale scored 0–100 [16]. It has published reference values [17] and stays reliable with small samples [18], so Maestro can be compared with other systems, not only with itself. |
| Q12 | Against the status quo | The real question for Nour: is it better than wiping her hands and tapping the phone? |
| Q13 | Likely daily use | Same wording as Phase 1 Q9, so imagined interest (Phase 1) can be compared with interest after real use (Phase II). |
| Q14–Q15 | Free text | Catches problems the closed questions missed, and turns them into concrete changes. Optional, so nobody is forced to write. |

## 3. Survey critique

A survey that does not name its own weaknesses invites over-reading of its results. The Phase II survey fixes three of Phase 1's problems and brings new ones.

**What it fixes from Phase 1:**

- **Leading wording.** The intro no longer praises the idea ("hands-free, gesture-controlled") and asks for critical answers. No question uses loaded words like "annoying".
- **Asymmetric scale.** Every rating uses a symmetric 5-point scale with a true middle, replacing Phase 1's three-option concern grid.
- **Imagined use.** Every question is about something the participant has just done, not an app they imagined.

**Its own limitations:**

- **Self-selection and a young sample.** Participants will mostly be classmates who come to the demo, so the sample stays young and comfortable with technology, as in Phase 1. Q1–Q3 make this visible but cannot fix it. At least a few participants aged 45 or older should be recruited deliberately, to represent Karim.
- **Demand characteristics.** The people who built Maestro run the session, so participants tend to be polite. The neutral intro, the anonymous form and filling it in away from the team reduce this, but do not remove it.
- **Novelty effect.** A first try of a new interface is often rated higher than it deserves. Q2 separates first-time gesture users, but only a repeat survey after a week of use would remove the effect.
- **Short sessions hide fatigue.** Arm fatigue builds up over minutes [6]. Five minutes of tasks understate what a 30-minute cooking session would feel like, so Q7 is a lower bound.
- **The task script shapes the answers.** Participants rate only the gestures the tasks make them use. The "Didn't use" and "Didn't see this" options stop forced ratings, but some gestures and rules will have few answers.
- **Lab conditions.** One laptop, one room, good light, clean hands. Recognition in a real kitchen, with flour, steam and poor light, may be worse than these ratings suggest.
- **Recall.** Rating each gesture after the session relies on memory. The observer sheet (§2.2) gives an independent record to check the self-reports against.
- **Acquiescence.** All six Q9 statements are worded positively, so people who tend to agree will inflate them. SUS avoids this by alternating positive and negative items [16]; Q9 accepted the risk to stay short.
- **Small sample.** A class demo yields perhaps 10–20 responses. Results should be reported as counts and medians, without significance tests. Likert answers are ordinal, so medians are used, except for SUS, which is designed to be averaged [16].
- **What it cannot answer.** It does not ask which gesture people would *choose* for each action. That needs an elicitation study [8], the role Phase 1's Q7 played, and it is the main open question about the gesture vocabulary (§6.1).

## 4. Results

**No responses have been collected yet.** None are reported here, and no figures should be added until the form has been run. The analysis is planned as follows:

- **Q11, SUS score** per participant [16]: for odd items, subtract 1 from the answer. For even items, subtract the answer from 5. Add the ten values and multiply by 2.5, giving 0–100. Report the mean and the range. Compare with the average of about 70 found across many systems [17].
- **Q4–Q5:** the share of "Easy" or "Very easy" per gesture, leaving out "Didn't use". The lowest-rated gestures are the first candidates for redesign.
- **Q6 against the observer sheet:** does the felt rate of unintended actions match the counted one?
- **Q9:** the median per statement. Any statement with a median below "Neither" points to a rule (R3–R8) that needs work.
- **Q13 against Phase 1 Q9:** does interest rise or fall once people have actually used Maestro?
- **Q14–Q15:** group the free-text answers into themes by hand.
- **Task success** from the observer sheet: the share of participants completing each task alone.

Save the Google Forms export as `docs/survey/phase2-responses.csv`. The existing `docs/survey/analyze_survey.py` reads the Phase 1 form, so it would need new question phrases before it can read this one.

## 5. Survey of existing systems and research

### 5.1 Existing products

| System | Input | Extra hardware | Knows who is using it | Adapts to context | Main limitation for Maestro's users |
|---|---|---|---|---|---|
| Spotify app (phone / desktop) | Touch, mouse, keyboard; voice through assistants | None | Yes, by account sign-in | Personal home and mixes | Needs clean hands or a voice that carries over a noisy kitchen |
| Smart speakers (Amazon Alexa, Google Assistant) | Voice | The speaker | Yes, by voice profile (Voice ID / Voice Match) | Personal results per voice | Fails in exactly the noise Phase 1 found in Nour's kitchen |
| BMW Gesture Control (in-car) | Hand gestures in front of a roof camera, e.g. circling a finger for volume | Car-integrated camera | No | In-car only | Small, fixed vocabulary; one location |
| Samsung Smart TV motion control (2012 models) | Camera-tracked hand moving an on-screen pointer | TV camera | No | No | Pointer-style control with an arm held up; the feature did not stay in later models |
| Microsoft Kinect (Xbox) | Full-body skeleton tracking, gestures and voice | Depth camera | Partly, through the console's sign-in | No | Discontinued; needed a dedicated sensor and living-room space |
| Ultraleap / Leap Motion | Precise hand tracking from an infrared sensor | Dedicated sensor | No | No | Extra device; short range above the sensor |
| Apple Watch Double Tap | Thumb and index pinch, detected on the wrist | Smartwatch | Yes, by wearer | Limited | Requires owning and wearing the watch; one gesture |

**What this shows.** No product combines four things:

- a plain webcam with no extra hardware,
- automatic identification of the listener,
- context-dependent content,
- a gesture vocabulary designed for music control.

Products that identify the user (Spotify, smart speakers) depend on touch or voice. Products that use gestures do not know who is gesturing, and most needed dedicated hardware that was later withdrawn. Maestro's niche is to identify the user through the phone they already carry and control the player with a webcam they already have.

### 5.2 Research Maestro builds on

- **Skeleton tracking.**
  - MediaPipe is a framework for on-device perception pipelines [1].
  - MediaPipe Hands tracks 21 3D landmarks per hand in real time from one RGB camera [2]. Maestro uses it for the hand poses and, in Maestro mode, to follow the index fingertip.
  - BlazePose tracks 33 body landmarks [3]. Maestro uses it for presence and for the chest-height gesture zone.
  - Google also offers a learned gesture classifier on top of the landmarks [15]. Phase 1 planned to use it; Phase II replaced it with rules based on which fingers are extended (§6.1).
- **Gesture classification.**
  - The $1 recognizer showed that a simple template matcher, needing no training data or libraries, can recognise single-stroke gestures accurately [4].
  - The $P recognizer treats a gesture as a cloud of points, so it ignores stroke order and direction [5]. DollarPy implements $P.
- **Gesture vocabularies.** Elicitation studies ask users to propose their own gestures for each action and keep the ones most people agree on [8]. This has been done for in-vehicle media players [9] and smart TVs [10].
- **Accidental activation.** The "Midas touch" problem: any natural movement may be read as a command [11].
- **Arm fatigue.** Mid-air interaction with a raised arm tires the shoulder ("gorilla arm") [6]. Prolonged use is possible only when the arm can rest [7].
- **Context.** Dey defines context as any information that characterises the situation of an entity relevant to the interaction [12]. Identity, activity, location and time are its main kinds.
- **Bluetooth proximity.**
  - BLE signal strength is a noisy measure of distance [14].
  - Devices that change their address for privacy can still be tracked through the content of their advertisements [13].
- **Usability measurement.** The System Usability Scale gives a 0–100 score from ten questions [16], with published reference values [17], and is among the most reliable short questionnaires at small sample sizes [18].

## 6. Critical analysis of Maestro Phase II

Each part below names the Phase 1 concern or design rule it tests and the Phase II survey question that will check it.

### 6.1 Gesture vocabulary vs. what users find natural (Phase 1 Q7; Phase II Q4–Q5)

| Action | Phase 1 mapping | Phase II mapping | Comment |
|---|---|---|---|
| Play / pause | Open palm | Open palm / circle | Unchanged. Phase 1's Q7 offered it. |
| Skip track | Swipe | Thumb ←/→ / swipe | **Phase 1's Q7 could not validate thumb-pointing**, because "thumb left/right" was not an option. Swipe survives in Maestro mode. |
| Volume | Pinch and move | Point ↑/↓ / swipe ↑/↓ | **Also not in Phase 1's options.** The change fixes Phase 1's own finding that the pinch is hard for Karim (§3.8 of the Phase 1 report). |
| Favourite | Thumbs up | Thumbs up / ✓ | Unchanged |
| Back / cancel | Fist | Fist / Z | Unchanged |

**Critique.** Phase II changed two of the five mappings to gestures respondents never saw. They were chosen by the team for **recognition reliability**: finger-state rules recognised 99.8 % of 900 simulated hands (`docs/gestures.md`). They were not chosen through an elicitation study [8]. The Phase II survey measures whether these gestures are *easy* (Q4), but not whether people would have *chosen* them; that still needs an elicitation study (§3).

The **$P choice** is technically sound for movement gestures [5]. Because $P ignores direction, left and right swipes look identical to it, so Maestro measures direction separately from the shape. For static hand poses, rules based on which fingers are extended replaced the DollarPy templates. Without that change, only the open palm was recognised reliably on a real webcam: a point cloud does not know which point belongs to which finger.

**Changed during Phase II testing.** In the team's own trials swipes were hard to land: a swipe only ended when the hand stopped, so moving back to the middle was recorded as part of it. A swipe now ends as soon as the finger heads back. Maestro mode also follows the index fingertip instead of the wrist, so a finger movement is enough. Q5 will show whether this fixed the problem for other people.

### 6.2 Misreading gestures (Phase 1 Q8 "misreading"; Phase II Q6)

**Safeguards in Phase II:**

- a pose must be held **still for 0.5 s**, and the fist (back / undo) for **1 s**, because a hand closing between two poses briefly makes a fist;
- a **moving hand never fires**;
- flickers shorter than **0.25 s** are ignored;
- Maestro-mode gestures start only from a READY state, with the hand above a chest-height line;
- everything that changes data shows a **3 s undo**, a Phase 1 rule kept in Phase II.

**Changed during Phase II testing.** Moving the highlight twice in the same direction used to need a different pose in between, and that in-between pose was often recognised and did something. Direction poses now repeat while held, like an arrow key, so no in-between pose is needed.

**Remaining risk.** The Midas touch problem [11] is reduced, not solved. A cook who points at a recipe on the wall holds `point_up`, which now even repeats, turning the volume up step by step. Phase 1 had a two-palm lock for this case; Phase II dropped it. **This is the most important open weakness.** The observer's count of unintended actions (§2.2) will show how often it happens.

### 6.3 Fatigue (Phase 1 Q8 "tired"; Phase II Q7)

- **Hand mode** suits long sessions: the poses can be made with the elbow resting.
- **Maestro mode** originally followed the wrist and needed the arm raised above chest height for every gesture, the posture that causes "gorilla arm" [6], [7]. Following the fingertip instead allows small finger movements, which should tire the arm less. This is a prediction, not yet a finding; Q7 will test it, and the short session makes Q7 a lower bound (§3).
- **Cost: more gestures per task.** Without a cursor, Maestro navigates with a highlight. Picking the sixth row of a list takes five "down" moves plus a confirm, where Phase 1 took one point and a hold. Holding a direction pose to repeat it now turns those five moves into one held pose, but typing is still slow. Freehand text entry is known to be slow [10], and the highlight keyboard needs several moves per letter. Early search suggestions (after 2 letters) reduce the cost but do not remove it.

### 6.4 Privacy (Phase 1 Q8 "privacy"; Phase II Q10)

- **Camera.** All processing stays on the laptop: MediaPipe runs on the device [1]. The annotated preview is streamed to the web app only over the laptop's own loopback address (127.0.0.1), so other computers cannot see it, and only gesture names travel to the other modules.
- **The preview cuts both ways.** Showing people what the camera sees is honest and helps them correct their gestures (Q9f), but it also reminds them that a camera is watching. Q10 measures which effect wins.
- **Bluetooth adds a new concern.** The `MAESTRO-U2` advertising name identifies the user to *anyone* nearby with a scanner, not only to Maestro. Address randomisation does not prevent this [13], because the name itself identifies the user. The module reports only registered phones and stores nothing else. That protects bystanders, but not the user's own broadcast. A rotating identifier that only Maestro can resolve would fix this (§7).

### 6.5 Self-consciousness (Phase 1 Q8 "self-conscious")

Maestro mode was designed around large conducting movements, which are visible and make self-consciousness worse. Fingertip tracking now allows much smaller movements. Hand-mode poses are small and familiar (thumbs up, a raised palm), so the default mode remains the socially safer one. Phase 1 §4.4 predicted that people under-report this concern; the Phase II survey does not ask about it directly, because a lab session with friends says little about using Maestro in public. That is a gap to note (§8).

### 6.6 Identity through Bluetooth (Phase II Q9a–b)

- **A nearby phone is not the person at the camera.** Bluetooth tells Maestro whose phone is nearby, not who is gesturing. If Omar's phone is in range and Nour is at the counter, Maestro must not assume the gestures are Omar's. The context rules keep control with the first user and require a 👍 to switch (R3). That still trusts whoever confirms, because gestures carry no user.
- **Signal strength is a rough distance measure** [14]. The −80 dBm "same room" threshold has to be tuned on site, and a phone in a pocket or bag reads weaker.
- **Setup cost.** The phone must run an advertiser app with the right name. A paired-phone mode without the app exists, but it is slower and cannot compare signal strength. Users without a set-up phone choose a profile on screen, or use Guest.

### 6.7 Context awareness (Phase II Q9c–d)

By Dey's definition [12], Maestro Phase II uses three of the four main kinds of context:

- **identity:** Bluetooth;
- **activity:** presence in front of the camera, and the current screen;
- **time:** time-of-day suggestions.

Location is only implicit, through Bluetooth range.

**Strength.** Each rule is visible and reversible. Every automatic change shows a toast, and switching user can be undone.

**Weaknesses:**

- the rules are hand-written and the same for everyone;
- the time-of-day suggestion is coarse: Workout every afternoon is wrong for most people (Q9c);
- an automatic action can surprise the user, for example R5 switching profiles when a phone leaves, or the screen dimming without explanation (Q9d).

### 6.8 Architecture (socket)

One TCP server connects every module, with newline-delimited JSON (agreement #2).

**Strengths:**

- language-neutral, so Python modules and the web UI interoperate;
- each module reconnects every 2 s, so start order does not matter;
- stale gestures are dropped while the server is down, so an old gesture never fires late;
- the context logic lives in one module; the web app keeps an offline copy only for its Dev Simulator.

**Weaknesses:**

- the server is a single point of failure;
- the browser cannot speak raw TCP, so the UI needs a WebSocket bridge, one more process to run;
- the app learns about a gesture only through the context module's answer, so if that module stops, camera gestures do nothing at all. Q9e will show whether the feedback still feels immediate.

## 7. Summary and recommendations

| | Strength | Weakness | Recommendation |
|---|---|---|---|
| Gestures | Reliable rules (99.8 % offline); two modes; swipes end on the way back | Two mappings not validated by users | Run the Phase II survey; add a short elicitation check of thumb skip and point volume [8] |
| Misreading | Hold times, stillness, undo; longer fist hold | No lock; repeat makes a stray point worse | Add a lock pose; compare Q6 with the observer count |
| Fatigue | Hand mode works with the elbow resting; fingertip tracking in Maestro mode | Many gestures per task; typing is slow | Keep hand mode as the default; add jump shortcuts, for example a long hold to jump to the first item |
| Privacy | On-device processing; preview stays on the laptop | The advertised name identifies the user to anyone | Use a rotating identifier that only Maestro can resolve |
| Identity | Hands-free sign-in | A nearby phone is not the person gesturing | Keep 👍 to switch; consider pairing the phone's arrival with presence at the camera |
| Context | Visible and reversible | Rules are coarse and identical for everyone | Learn suggestions per user from listening history |
| Survey | Phase II measures real use, with symmetric scales and SUS | Young, friendly sample; short sessions; no responses yet | Run it with at least a few participants aged 45+, and repeat it after a week of use |

## 8. Limits of this analysis

- **No user data yet.** Both surveys are instruments; Phase 1's responses are not on file and Phase II's have not been collected. Every claim about users in §6 is a prediction to test, not a finding.
- The comparison of products in §5.1 is based on publicly described features, not on lab testing.
- The technical figures for Maestro (99.8 % pose accuracy, the arm-gesture test samples) come from offline tests with simulated input, not from users.
- Self-consciousness in public (§6.5) is not measured by the Phase II survey.
- A usability test with the personas' user groups, especially older users like Karim, is still needed before claiming that Maestro is easier than touch for them.

## References

[1] C. Lugaresi et al., "MediaPipe: A Framework for Building Perception Pipelines," arXiv:1906.08172, 2019. https://doi.org/10.48550/arxiv.1906.08172

[2] F. Zhang et al., "MediaPipe Hands: On-device Real-time Hand Tracking," arXiv:2006.10214, 2020. https://doi.org/10.48550/arxiv.2006.10214

[3] V. Bazarevsky et al., "BlazePose: On-device Real-time Body Pose Tracking," arXiv:2006.10204, 2020. https://doi.org/10.48550/arxiv.2006.10204

[4] J. O. Wobbrock, A. D. Wilson and Y. Li, "Gestures without libraries, toolkits or training: a $1 recognizer for user interface prototypes," in *Proc. ACM UIST*, 2007. https://doi.org/10.1145/1294211.1294238

[5] R.-D. Vatavu, L. Anthony and J. O. Wobbrock, "Gestures as point clouds: a $P recognizer for user interface prototypes," in *Proc. ACM ICMI*, 2012. https://doi.org/10.1145/2388676.2388732

[6] S. Jang, W. Stuerzlinger, S. Ambike and K. Ramani, "Modeling Cumulative Arm Fatigue in Mid-Air Interaction based on Perceived Exertion and Kinetics of Arm Motion," in *Proc. ACM CHI*, 2017. https://doi.org/10.1145/3025453.3025523

[7] J. T. Hansberger et al., "Dispelling the Gorilla Arm Syndrome: The Viability of Prolonged Gesture Interactions," in *Virtual, Augmented and Mixed Reality*, LNCS, Springer, 2017. https://doi.org/10.1007/978-3-319-57987-0_41

[8] P. Vogiatzidakis and P. Koutsabasis, "Gesture Elicitation Studies for Mid-Air Interaction: A Review," *Multimodal Technologies and Interaction*, vol. 2, no. 4, 2018. https://doi.org/10.3390/mti2040065

[9] N. Zhang et al., "Mid-air gestures for in-vehicle media player: elicitation, segmentation, recognition, and eye-tracking testing," *SN Applied Sciences*, 2022. https://doi.org/10.1007/s42452-022-04992-3

[10] G. Ren and E. O'Neill, "Freehand gestural text entry for interactive TV," in *Proc. EuroITV*, 2013. https://doi.org/10.1145/2465958.2465966

[11] H. Wu and J. Wang, "A visual attention-based method to address the midas touch problem existing in gesture-based interaction," *The Visual Computer*, 2015. https://doi.org/10.1007/s00371-014-1060-0

[12] A. K. Dey, "Understanding and Using Context," *Personal and Ubiquitous Computing*, vol. 5, 2001. https://doi.org/10.1007/s007790170019

[13] J. K. Becker, D. Li and D. Starobinski, "Tracking Anonymized Bluetooth Devices," *Proceedings on Privacy Enhancing Technologies*, 2019. https://doi.org/10.2478/popets-2019-0036

[14] Z. Su, K. Pahlavan and E. Agu, "Performance Evaluation of COVID-19 Proximity Detection Using Bluetooth LE Signal," *IEEE Access*, vol. 9, 2021. https://doi.org/10.1109/access.2021.3064323

[15] G. Sung et al., "On-device Real-time Hand Gesture Recognition," arXiv:2111.00038, 2021. https://doi.org/10.48550/arxiv.2111.00038

[16] J. Brooke, "SUS: A 'quick and dirty' usability scale," in *Usability Evaluation in Industry*, P. W. Jordan et al., Eds. London: Taylor & Francis, 1996, pp. 189–194.

[17] A. Bangor, P. T. Kortum and J. T. Miller, "An Empirical Evaluation of the System Usability Scale," *International Journal of Human–Computer Interaction*, vol. 24, no. 6, pp. 574–594, 2008. https://doi.org/10.1080/10447310802205776

[18] T. S. Tullis and J. N. Stetson, "A Comparison of Questionnaires for Assessing Website Usability," in *Proc. Usability Professionals Association Conference*, 2004.
