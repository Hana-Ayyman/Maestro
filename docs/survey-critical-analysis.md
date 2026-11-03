# Survey & Critical Analysis: Phase II (Adel)

**Rubric item:** *Survey & Critical Analysis* (1 pt).

Phase 1 (§4) **designed** the user survey: the Google Form "Maestro: Gesture-Controlled Music App, User Research Survey", 12 questions in 4 sections. It also **critiqued the instrument**:

- self-selection bias,
- leading wording,
- the uneven Q8 scale,
- social-desirability bias.

Phase II does three things:

1. **analyses the responses** (§2),
2. **surveys existing systems and research** Maestro competes with or builds on (§3),
3. **critically analyses Maestro Phase II** against the users' concerns and that literature (§4–§5).

---

## 1. Method

- **Instrument:** the Phase 1 form, unchanged, so the results stay comparable.
- **Sample:** MSA University student network plus the shared link. As Phase 1 §4.4 warned, expect a sample that is mostly aged 18–24 and comfortable with technology. Results describe that group, not the general public.
- **Analysis:** `docs/survey/analyze_survey.py` reads the Google Forms CSV export and writes [survey/results.md](survey/results.md):
  - counts and percentages per question;
  - mean, median and spread for the 1–5 scales (Q5, Q6, Q9);
  - Q9 split by prior gesture experience (Q4) and by comfort with technology (Q6), which tests the novelty bias Phase 1 §4.3 predicted;
  - all free-text answers listed for theming by hand.
- **How the results feed the design:**
  - Q7 (the most natural gesture per action) is compared with the Phase II gesture mapping (§4.1).
  - Q8 (concerns) sets the order of the critical analysis (§4.2–§4.5).

## 2. Results

> **Needs the response export.** Run `python docs/survey/analyze_survey.py <responses.csv> -o docs/survey/results.md`. Then write the key findings here: the share of respondents reporting busy-hand friction (Q3), the top Q7 choice per action, the Q8 concern ranking, and Q9 overall and by group. The analysis in §4 says which result confirms or challenges each design decision.

## 3. Survey of existing systems and research

### 3.1 Existing products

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

### 3.2 Research Maestro builds on

- **Skeleton tracking.**
  - MediaPipe is a framework for on-device perception pipelines [1].
  - MediaPipe Hands tracks 21 3D landmarks per hand in real time from one RGB camera [2]. Maestro's hand mode uses it.
  - BlazePose tracks 33 body landmarks [3]. Maestro mode uses it to follow the wrist.
  - Google also offers a learned gesture classifier on top of the landmarks [15]. Phase 1 planned to use it; Phase II replaced it with rules based on which fingers are extended (§4.1).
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

## 4. Critical analysis of Maestro Phase II

### 4.1 Gesture vocabulary vs. what users find natural (Q7)

| Action | Phase 1 mapping | Phase II mapping | Comment |
|---|---|---|---|
| Play / pause | Open palm | Open palm / circle | Unchanged. Q7 can confirm it directly. |
| Skip track | Swipe | Thumb ←/→ / swipe | **Q7 cannot validate thumb-pointing**, because "thumb left/right" was not an answer option. Swipe survives only in Maestro mode. |
| Volume | Pinch and move | Point ↑/↓ / swipe ↑/↓ | **Also not in Q7's options.** The change fixes Phase 1's own finding that the pinch is hard for Karim (§3.8). |
| Favourite | Thumbs up | Thumbs up / ✓ | Unchanged |
| Back / cancel | Fist | Fist / Z | Unchanged |

**Critique.** Phase II changed two of the five mappings Q7 asked about, to options respondents never saw. The survey therefore supports play/pause, favourite and back, but says nothing about the new skip and volume gestures. Phase II's mappings were chosen by the team for **recognition reliability**: finger-state rules recognised 99.8 % of 900 simulated hands (gestures.md). They were not chosen through an elicitation study [8]. A short follow-up in which users perform each action freely would close this gap (§5).

The **$P choice** is technically sound for arm gestures [5]. Because $P ignores direction, left and right swipes look identical to it. Mazen handles this correctly by measuring direction separately from the shape (gestures.md, "Why it works this way"). For static hand poses, rules based on which fingers are extended replaced the DollarPy templates. Without that change, only the open palm was recognised reliably on a real webcam: a point cloud does not know which point belongs to which finger.

### 4.2 Misreading gestures (Q8, "the app misreading my gestures")

**Safeguards in Phase II:**

- a pose must be held **still for 0.5 s**;
- a **moving hand never fires**;
- flickers shorter than **0.25 s** are ignored;
- Maestro-mode gestures must start above a chest-height line, from a READY state;
- everything that changes data shows a **3 s undo**, a Phase 1 rule kept in Phase II.

**Remaining risk.** The Midas touch problem [11] is reduced, not solved. A cook who points at a recipe on the wall holds `point_up`, which turns the volume up. Phase 1 had a two-palm lock for this case; Phase II dropped it because the gesture module does not report two-hand poses. **This is the most important open weakness.**

### 4.3 Fatigue (Q8, "my hand or arm getting tired")

- **Hand mode** suits long sessions: the poses can be made with the elbow resting.
- **Maestro mode** needs the hand raised above chest height for every gesture, the posture that causes "gorilla arm" [6], [7]. It is offered as an optional, expressive mode, and the scenario has Nour switch back when her arm tires.
- **New cost: more gestures per task.** Removing the cursor means navigating with the highlight. Picking the sixth row of a list takes five "down" gestures plus a confirm, where Phase 1 took one point and a hold. Typing is worst. Freehand text entry is known to be slow [10], and the highlight keyboard needs several moves per letter. Early suggestions (after 2 letters) reduce the cost but do not remove it.

### 4.4 Privacy (Q8, "my privacy, camera always on")

- **Camera.** All processing stays on the laptop: MediaPipe runs on the device [1]. No frame leaves the gesture module; only gesture names travel over the socket.
- **Bluetooth adds a new concern.** The `MAESTRO-U2` advertising name identifies the user to *anyone* nearby with a scanner, not only to Maestro. Address randomisation does not prevent this [13], because the name itself identifies the user. The module reports only registered phones and stores nothing else. That protects bystanders, but not the user's own broadcast. A rotating identifier that only Maestro can resolve would fix this (§5).

### 4.5 Self-consciousness (Q8, "feeling self-conscious using it in public")

Maestro mode's conducting movements are large and visible. That is the point of the mode, but it makes the self-consciousness concern worse. Hand-mode poses are small and familiar (thumbs up, a raised palm), so the default mode is the socially safer one. Phase 1 §4.4 also predicted that respondents under-report this concern, so the true level is likely higher than Q8 shows.

### 4.6 Identity through Bluetooth

- **A nearby phone is not the person at the camera.** Bluetooth tells Maestro whose phone is nearby, not who is gesturing. If Omar's phone is in range and Nour is at the counter, Maestro must not assume the gestures are Omar's. The context rules keep control with the first user and require a 👍 to switch (R3). That still trusts whoever confirms, because gestures carry no user (agreement #2).
- **Signal strength is a rough distance measure** [14]. The −80 dBm "same room" threshold has to be tuned on site, and a phone in a pocket or bag reads weaker.
- **Users without a set-up phone** fall back to choosing a profile on screen, or using Guest.

### 4.7 Context awareness

By Dey's definition [12], Maestro Phase II uses three of the four main kinds of context:

- **identity:** Bluetooth;
- **activity:** presence, and the current screen;
- **time:** time-of-day suggestions.

Location is only implicit, through Bluetooth range.

**Strength.** Each rule is visible and reversible. Every automatic change shows a toast, and switching user can be undone.

**Weaknesses:**

- the rules are hand-written and the same for everyone;
- the time-of-day suggestion is coarse: Workout every afternoon is wrong for most people;
- an automatic action can surprise the user, for example R5 switching profiles when a phone leaves.

### 4.8 Architecture (socket)

One TCP server connects every module, with newline-delimited JSON (agreement #2).

**Strengths:**

- language-neutral, so Python modules and the web UI interoperate;
- each module reconnects every 2 s, so start order does not matter;
- stale gestures are dropped while the server is down, so an old gesture never fires late.

**Weaknesses:**

- the server is a single point of failure;
- the browser cannot speak raw TCP, so the UI needs a WebSocket bridge, one more process to run. To keep the 100 ms feedback rule, the bridge forwards `gesture_detected` to the UI directly instead of waiting for the context module's answer.

## 5. Summary and recommendations

| | Strength | Weakness | Recommendation |
|---|---|---|---|
| Gestures | Reliable rules (99.8 % offline); two modes | Two mappings not validated by users; no lock | Run a short elicitation check of thumb skip and point volume [8]. Add a lock pose. |
| Fatigue | Hand mode works with the elbow resting | Maestro mode tires the arm; many gestures per task | Keep hand mode as the default. Add jump shortcuts, for example a long hold to jump to the first item. |
| Privacy | On-device processing; only registered phones reported | The advertised name identifies the user to anyone | Use a rotating identifier that only Maestro can resolve |
| Identity | Hands-free sign-in | A nearby phone is not the person gesturing | Keep 👍 to switch; consider pairing the phone's arrival with presence at the camera |
| Context | Visible and reversible | Rules are coarse and identical for everyone | Learn suggestions per user from listening history |
| Survey | Grounded the Phase 1 design | Biased sample; Q7 predates Phase II gestures | Test with older and less tech-comfortable users (Karim's group) |

## 6. Limits of this analysis

- The comparison of products in §3.1 is based on publicly described features, not on lab testing.
- The technical figures for Maestro (99.8 % pose accuracy, 280 arm-gesture samples) come from Mazen's offline tests with simulated input, not from users.
- A usability test with the personas' user groups is still needed before claiming that Maestro is easier than touch for them.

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
