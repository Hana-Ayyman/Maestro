"""Phase IV camera features inside the gesture module's process.

The gesture module (gesture/gesture_module.py, Mazen) owns the webcam: only one program can
open it. This pipeline runs the Phase IV stages on their own thread, on the newest camera
frame, so hand-gesture latency is unchanged:

    objects  YOLO11n + ByteTrack; $1 on object paths     (vision/objects)
    face     YuNet + SFace identification; age / gender   (vision/face)
    emotion  FER+ with smoothing                          (vision/emotion)
    gaze     Face Mesh iris + 9-point calibration         (vision/gaze)
    ar       3D vinyl record above the cup or hand        (vision/ar)

Every stage gets the frame and a `shared` dict (later stages read what earlier ones found,
e.g. emotion reads the face crop, AR reads the objects and the hand). A stage that raises
is logged and skipped for that frame; the others keep running. Stages draw onto the preview
the gesture module streams to the web app (mirrored, like the preview).
"""
import threading
import time
import traceback
from pathlib import Path

MODELS = Path(__file__).resolve().parent / "models"
STAGE_NAMES = ("objects", "face", "emotion", "gaze", "ar")


class Pipeline:
    def __init__(self, stages, send):
        self.stages = list(stages)
        self.send = send                 # send(msg_type, data)
        self.hand_px = None              # set by the gesture loop: main hand landmarks in pixels
        self.shared = {}
        self._errors = {}
        self._thread = None
        self._running = False

    # -- building from the gesture module's flags ---------------------------------
    @classmethod
    def build(cls, send, enabled=STAGE_NAMES, models_dir=MODELS, log=print):
        stages = []
        for name in STAGE_NAMES:
            if name not in enabled:
                continue
            try:
                stages.append(_make(name, Path(models_dir)))
                log(f"vision: {name} on")
            except Exception as e:           # a missing model turns one feature off, not the module
                log(f"vision: {name} OFF ({e}). Run: python scripts/get_models.py")
        return cls(stages, send)

    # -- per frame ------------------------------------------------------------------
    def process(self, frame, now):
        shared = {"hand_px": self.hand_px}
        for stage in self.stages:
            try:
                for msg_type, data in stage.process(frame, now, shared) or []:
                    self.send(msg_type, data)
            except Exception:
                self._report(stage)
        self.shared = shared

    def on_message(self, msg):
        """Socket messages for the stages (calibration, ui_state); replies go back out."""
        for stage in self.stages:
            handler = getattr(stage, "on_message", None)
            if handler is None:
                continue
            try:
                for msg_type, data in handler(msg) or []:
                    self.send(msg_type, data)
            except Exception:
                self._report(stage)

    def draw(self, frame, mirror=True):
        for stage in self.stages:
            draw = getattr(stage, "draw", None)
            if draw is None:
                continue
            try:
                draw(frame, self.shared, mirror=mirror)
            except Exception:
                self._report(stage)
        return frame

    def _report(self, stage):
        name = getattr(stage, "name", type(stage).__name__)
        self._errors[name] = self._errors.get(name, 0) + 1
        if self._errors[name] in (1, 100, 1000):
            print(f"vision: {name} error #{self._errors[name]}\n{traceback.format_exc(limit=3)}")

    # -- own thread on the camera -------------------------------------------------------
    def start(self, camera):
        if not self.stages:
            return self
        self._running = True

        def loop():
            seq = 0
            while self._running and not camera.failed:
                frame, new_seq = camera.next_frame(seq)
                if frame is None or new_seq == seq:
                    continue
                seq = new_seq
                self.process(frame, time.monotonic())

        self._thread = threading.Thread(target=loop, daemon=True, name="vision")
        self._thread.start()
        return self

    def stop(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=2)


def _make(name, models):
    if name == "objects":
        from vision.objects.detector import ObjectStage, YoloTracker
        return ObjectStage(YoloTracker(str(_need(models / "yolo11n.pt"))))
    if name == "face":
        from vision.face.identify import build
        _need(models / "face_recognition_sface_2021dec.onnx")
        return build(models)
    if name == "emotion":
        from vision.emotion.ferplus import EmotionStage, FerPlus
        return EmotionStage(FerPlus(_need(models / "emotion-ferplus-8.onnx")))
    if name == "gaze":
        from vision.gaze.stage import FaceMeshFeatures, GazeStage
        return GazeStage(FaceMeshFeatures())
    if name == "ar":
        from vision.ar.vinyl import ArStage
        return ArStage()
    raise ValueError(name)


def _need(path):
    if not Path(path).exists():
        raise FileNotFoundError(f"{Path(path).name} missing")
    return path
