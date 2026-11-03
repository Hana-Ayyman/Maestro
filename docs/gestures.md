# Maestro gesture list (Phase 2 agreement #1)

Decided by Mazen on 2 Nov 2026. Marwan: please check that the default actions fit your context rules. The **gesture names** are fixed, because they are what goes over the socket. The **actions** can be changed in the context logic without touching the gesture module.

Maestro has two gesture modes.

| | Hand mode (default) | Maestro mode (the fun one) |
|---|---|---|
| What you do | Hold a hand pose still | Conduct: draw shapes in the air with your index finger |
| Tracked with | MediaPipe Hands (21 3D points per hand) | MediaPipe Hands (index fingertip path); MediaPipe Pose (body skeleton) gives the gesture zone |
| Classified by | Which fingers are extended or curled | DollarPy ($P) on the path the fingertip draws |
| Good for | Everyday use: precise, not tiring | Showing off; covers "classify the movement using DollarPy" in the rubric |

**Switching modes:** hold the 🤟 "love you" sign (index and pinky up; the thumb is optional, so 🤘 works too) for 1.5 s. It works in both modes. The UI can also send `set_mode`, and pressing `m` in the module window (`--window`) works for testing. Every switch is announced with `mode_changed`.

## Hand mode: 8 poses

Hold the pose still. A ring fills around your hand and the pose fires after **0.5 s**. The fist (Back) needs **1 s**, because a hand closing on its way between other poses briefly makes a fist. The four direction poses (thumb left / right, point up / down) repeat every 0.8 s while you keep holding them, like holding an arrow key, so you can move the highlight several steps or change the volume without another pose in between. The other poses fire once; drop your hand (or change pose) and show it again to repeat them. A moving hand never fires. Misreads shorter than 0.25 s are ignored, so a flickering reading does not restart the hold.

The five circles in the top-right corner show which fingers the module sees as extended (T I M R P = thumb, index, middle, ring, pinky). If a pose isn't recognised, check them first.

| Name (socket value) | Pose | Default action |
|---|---|---|
| `open_palm` | Open hand, palm to the camera | Play / pause |
| `fist` | Closed fist | Back / cancel |
| `thumb_up` | 👍 | Like (add to Favorites) / confirm |
| `thumb_down` | 👎 | Unlike (remove from Favorites) |
| `thumb_right` | Thumb pointing to your right | Next track |
| `thumb_left` | Thumb pointing to your left | Previous track |
| `point_up` | Index finger pointing up, other fingers curled | Volume up |
| `point_down` | Index finger pointing down, other fingers curled | Volume down |

Either hand works, at any distance. If both hands are in view, the closer (bigger) one is used. Direction is read from the finger itself, with ±45° of tolerance.

## Maestro mode: 7 air gestures

1. Keep your hand above the purple line on the preview (about chest height). The line only appears when your shoulders are in view; without them there is no line.
2. Hold your fingertip still until its circle turns green: **READY**.
3. Draw the gesture with your index finger, then stop. Moving your whole hand works too.

A swipe ends as soon as your finger heads back the way it came, so you can swipe and return to the middle in one movement. Other shapes end when you stop. Dropping your hand below the line, or out of view for more than a quarter of a second, cancels a gesture. That way, raising or lowering your arm is never read as a swipe.

| Name (socket value) | How to perform | Default action |
|---|---|---|
| `swipe_right` | Move the hand to the right in a straight line | Next track |
| `swipe_left` | Move the hand to the left | Previous track |
| `swipe_up` | Move the hand straight up | Volume up |
| `swipe_down` | Move the hand straight down (stay above the line) | Volume down |
| `circle` | Draw a circle, either direction | Play / pause |
| `check` | Draw a tick ✓: short stroke down, long stroke up | Like / confirm |
| `z` | Draw a Z | Back / cancel |

Both modes cover the same core actions, so a user can stay in either one.

## Why it works this way

- **Hand poses come from finger states.** Each finger is extended when its tip is clearly farther from the wrist than its middle joint is; a curled finger folds back towards the palm. The thumb is extended when its tip is away from where it rests in a fist. These compare distances inside the hand (in 3D), so they work at any angle, distance or hand size, without any templates. A first version matched hand poses with DollarPy templates instead. On a real webcam it recognised only the open palm reliably, because DollarPy compares point clouds without knowing which point is which finger.
- **Direction is measured.** Thumb and pointing direction come from the finger's own line on screen. For swipes, DollarPy decides "horizontal line" and the movement decides left or right. ($P ignores which way a shape was drawn.)
- **DollarPy is used where it fits:** classifying the movement in Maestro mode, which is what the rubric item asks for. The fingertip replaced the Pose wrist on 3 Nov 2026: a finger traces cleaner shapes and needs far less effort than swinging the arm.
- **Offline tests (no camera).**
  - **Hand poses:** 900 simulated hands (tilted up to ±40°, either hand, sizes 0.4–1.6×, jittered, with depth noise) were 99.8% correct. The two misses were diagonal thumbs right at the 45° boundary.
  - **Arm gestures:** 280 noisy samples, none mistaken.
- **Changes from Phase 1.**
  - Thumb left/right replaces swipes for next/previous.
  - Pointing up/down replaces pinch for volume.
  - 🤟 now switches mode instead of opening help. Help is still reachable by voice or by pointing at the help button.

## Tuning

- **Hand poses:** thresholds are in `hand_poses.HandConfig`, and timing (0.5 s hold, 1 s fist, 1.5 s mode switch, 0.25 s glitch allowance) in `hand_poses.PoseConfig`.
- **Arm gestures:** the DollarPy threshold is `--min-score 0.40`. Recording 3–5 samples per gesture with `record_templates.py` adapts it to your arm and camera.
- **Arm:** Maestro mode uses the right arm by default; pass `--hand left` for the left arm.
