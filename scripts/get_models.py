"""Download the Phase IV camera models into vision/models/ (git-ignored). Run once:

    python scripts/get_models.py

MediaPipe's hand, pose and face-mesh models ship inside the mediapipe package, so they
are not downloaded here. Each file is checked against a minimum size (a GitHub LFS error
page is a few hundred bytes) and skipped if it is already there.
"""
import sys
import urllib.request
from pathlib import Path

MODELS = Path(__file__).resolve().parent.parent / "vision" / "models"
FILES = [
    # (file name, url, minimum bytes, used by)
    ("yolo11n.pt", "https://github.com/ultralytics/assets/releases/download/v8.3.0/yolo11n.pt", 5_000_000, "objects: YOLO11n"),
    ("face_detection_yunet_2023mar.onnx",
     "https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx", 200_000, "face: YuNet detector"),
    ("face_recognition_sface_2021dec.onnx",
     "https://github.com/opencv/opencv_zoo/raw/main/models/face_recognition_sface/face_recognition_sface_2021dec.onnx", 30_000_000, "face: SFace embeddings"),
    ("emotion-ferplus-8.onnx",
     "https://github.com/onnx/models/raw/main/validated/vision/body_analysis/emotion_ferplus/model/emotion-ferplus-8.onnx", 30_000_000, "emotion: FER+"),
    ("age_deploy.prototxt", "https://github.com/smahesh29/Gender-and-Age-Detection/raw/master/age_deploy.prototxt", 1_000, "face: age (Levi & Hassner)"),
    ("age_net.caffemodel", "https://github.com/smahesh29/Gender-and-Age-Detection/raw/master/age_net.caffemodel", 40_000_000, "face: age (Levi & Hassner)"),
    ("gender_deploy.prototxt", "https://github.com/smahesh29/Gender-and-Age-Detection/raw/master/gender_deploy.prototxt", 1_000, "face: gender (Levi & Hassner)"),
    ("gender_net.caffemodel", "https://github.com/smahesh29/Gender-and-Age-Detection/raw/master/gender_net.caffemodel", 40_000_000, "face: gender (Levi & Hassner)"),
    # A COCO val2017 kitchen photo (cups, bottles) for the offline YOLO test.
    ("test_kitchen.jpg", "http://images.cocodataset.org/val2017/000000397133.jpg", 50_000, "objects: offline test image"),
]


def main():
    MODELS.mkdir(parents=True, exist_ok=True)
    failed = 0
    for name, url, min_bytes, use in FILES:
        path = MODELS / name
        if path.exists() and path.stat().st_size >= min_bytes:
            print(f"ok      {name}")
            continue
        print(f"get     {name}  ({use})", flush=True)
        try:
            urllib.request.urlretrieve(url, path)
        except Exception as e:
            print(f"FAILED  {name}: {e}")
            failed += 1
            continue
        size = path.stat().st_size
        if size < min_bytes:
            print(f"FAILED  {name}: only {size} bytes")
            path.unlink()
            failed += 1
        else:
            print(f"done    {name}  {size / 1e6:.1f} MB", flush=True)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
