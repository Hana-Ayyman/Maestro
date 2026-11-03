"""MediaPipe Pose skeleton tracking (grown out of skeleton_tracking.py).

Gives the gesture code what it needs each frame: the gesturing wrist, the
elbow, the shoulder midpoint and the shoulder width, in pixels. x is mirrored
so it matches the mirrored preview: moving your hand to your right moves it
to the right on screen.

Pose is a whole-body model: it has only three rough points per hand (thumb,
index, pinky) and no finger joints. Those points look misplaced on a close-up
hand, so we don't draw them. MediaPipe Hands runs alongside it for the real
21-point hand skeleton, which the hand poses (hand_poses.py) are read from.
"""
from dataclasses import dataclass

import cv2
import mediapipe as mp

mp_pose = mp.solutions.pose
mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils
mp_styles = mp.solutions.drawing_styles
PL = mp_pose.PoseLandmark

# Face points (0-10) and Pose's rough hand points (17-22) are not drawn.
HIDDEN = set(range(0, 11)) | set(range(17, 23))
BODY_CONNECTIONS = [c for c in mp_pose.POSE_CONNECTIONS if not set(c) & HIDDEN]
BODY_POINTS = [i for i in range(33) if i not in HIDDEN]


@dataclass
class TrackResults:
    pose: object            # mediapipe pose landmarks or None
    hands: list             # mediapipe hand landmarks, one per hand
    hand_px: list           # the same hands as 21 (x, y, z) pixel points, x mirrored

    def main_hand(self):
        """The biggest (closest) hand in view, or None."""
        return max(self.hand_px, key=lambda h: (h[0][0] - h[9][0]) ** 2 + (h[0][1] - h[9][1]) ** 2,
                   default=None)


@dataclass
class BodySample:
    wrist: tuple            # None when the wrist is not visible
    elbow: tuple
    shoulder_mid: tuple
    shoulder_width: float


class SkeletonTracker:
    def __init__(self, hand="right", model_complexity=1, min_visibility=0.5):
        self.hand = hand
        self.min_visibility = min_visibility
        side = "RIGHT" if hand == "right" else "LEFT"
        self.wrist_id = PL[f"{side}_WRIST"]
        self.elbow_id = PL[f"{side}_ELBOW"]
        self.pose = mp_pose.Pose(
            model_complexity=model_complexity,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.7,
            smooth_landmarks=True,
        )
        self.hands = mp_hands.Hands(
            max_num_hands=2,
            model_complexity=1,
            min_detection_confidence=0.6,
            min_tracking_confidence=0.5,
        )

    def process(self, frame):
        """Run Pose (and Hands) on a raw (un-mirrored) BGR frame.

        Returns (results, sample). sample is None when no body is found.
        """
        h, w = frame.shape[:2]
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        pose = self.pose.process(rgb).pose_landmarks
        hands = self.hands.process(rgb).multi_hand_landmarks or []
        hand_px = [[((1 - p.x) * w, p.y * h, p.z * w) for p in hand.landmark] for hand in hands]
        results = TrackResults(pose, hands, hand_px)
        if not pose:
            return results, None
        lm = pose.landmark

        def px(i):
            return ((1 - lm[i].x) * w, lm[i].y * h)

        left, right = px(PL.LEFT_SHOULDER), px(PL.RIGHT_SHOULDER)
        shoulder_mid = ((left[0] + right[0]) / 2, (left[1] + right[1]) / 2)
        shoulder_width = abs(left[0] - right[0])
        if min(lm[PL.LEFT_SHOULDER].visibility, lm[PL.RIGHT_SHOULDER].visibility) < self.min_visibility \
                or shoulder_width < 10:
            return results, None
        wrist = px(self.wrist_id) if lm[self.wrist_id].visibility >= self.min_visibility else None
        return results, BodySample(wrist, px(self.elbow_id), shoulder_mid, shoulder_width)

    def draw(self, frame, results):
        if results.pose:
            h, w = frame.shape[:2]
            lm = results.pose.landmark
            seen = {i: (int(lm[i].x * w), int(lm[i].y * h))
                    for i in BODY_POINTS if lm[i].visibility >= self.min_visibility}
            for a, b in BODY_CONNECTIONS:
                if a in seen and b in seen:
                    cv2.line(frame, seen[a], seen[b], (230, 230, 230), 2, cv2.LINE_AA)
            for p in seen.values():
                cv2.circle(frame, p, 5, (124, 92, 255), -1, cv2.LINE_AA)
        for hand in results.hands:
            mp_draw.draw_landmarks(frame, hand, mp_hands.HAND_CONNECTIONS,
                                   mp_styles.get_default_hand_landmarks_style(),
                                   mp_styles.get_default_hand_connections_style())

    def close(self):
        self.pose.close()
        self.hands.close()
