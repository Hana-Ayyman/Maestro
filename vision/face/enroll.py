"""Enroll a team member's face for face identification (U1-U5, as in bluetooth/users.json).

    python -m vision.face.enroll --user U2 --camera 0 --count 5     # look at the webcam
    python -m vision.face.enroll --user U2 --from-dir photos/hana   # or use photos

Saves the SFace embeddings to vision/face/enrolled/U2.npy (git-ignored: faces are personal
data and stay on the demo laptop). Five photos with slightly different angles are enough.
"""
import argparse
import sys
import time
from pathlib import Path

import cv2
import numpy as np

from .identify import ENROLLED_DIR, SFaceEmbedder, YuNetDetector

MODELS = Path(__file__).resolve().parent.parent / "models"


def embeddings_from(frames, det, emb):
    out = []
    for frame in frames:
        faces = sorted(det(frame), key=lambda f: f.area, reverse=True)
        if faces:
            out.append(emb(frame, faces[0]))
    return out


def from_camera(index, count):
    cap = cv2.VideoCapture(index)
    frames = []
    try:
        while len(frames) < count:
            ok, frame = cap.read()
            if not ok:
                sys.exit("camera not available")
            cv2.imshow("Enroll: look at the camera, press space for each photo (q quits)", frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord(" "):
                frames.append(frame.copy())
                print(f"photo {len(frames)}/{count}")
                time.sleep(0.2)
            elif key == ord("q"):
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()
    return frames


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--user", required=True, choices=["U1", "U2", "U3", "U4", "U5"])
    ap.add_argument("--camera", type=int)
    ap.add_argument("--from-dir")
    ap.add_argument("--count", type=int, default=5)
    args = ap.parse_args()
    det = YuNetDetector(MODELS / "face_detection_yunet_2023mar.onnx")
    emb = SFaceEmbedder(MODELS / "face_recognition_sface_2021dec.onnx")
    if args.from_dir:
        frames = [cv2.imread(str(p)) for p in sorted(Path(args.from_dir).iterdir())
                  if p.suffix.lower() in (".jpg", ".jpeg", ".png")]
    else:
        frames = from_camera(args.camera or 0, args.count)
    vectors = embeddings_from([f for f in frames if f is not None], det, emb)
    if not vectors:
        sys.exit("no face found in any photo")
    ENROLLED_DIR.mkdir(parents=True, exist_ok=True)
    path = ENROLLED_DIR / f"{args.user}.npy"
    np.save(path, np.array(vectors))
    print(f"saved {len(vectors)} face embeddings to {path}")


if __name__ == "__main__":
    main()
