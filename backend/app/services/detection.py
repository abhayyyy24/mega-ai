import io
import urllib.request
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision
from PIL import Image

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/"
    "face_detector/blaze_face_short_range/float16/1/"
    "blaze_face_short_range.tflite"
)
MODEL_PATH = Path(__file__).parent / "blaze_face_short_range.tflite"


def _ensure_model() -> str:
    """Downloads the MediaPipe model file if not already present."""
    if not MODEL_PATH.exists():
        logger.info("Downloading MediaPipe face detection model...")
        urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
        logger.info("Model downloaded to %s", MODEL_PATH)
    return str(MODEL_PATH)


@dataclass
class DetectionOutput:
    """
    Returned by the detector for every frame processed.
    If no face is found, face_detected is False and all
    other fields are None.
    """
    face_detected: bool
    x: int | None = None
    y: int | None = None
    width: int | None = None
    height: int | None = None
    confidence: float | None = None
    frame_width: int | None = None
    frame_height: int | None = None


class FaceDetector:
    """
    Wraps MediaPipe Tasks FaceDetector to provide per-frame detection
    without any OpenCV dependency.

    Lifecycle:
        detector = FaceDetector()
        result   = detector.detect(jpeg_bytes)
        detector.close()

    Or use as a context manager:
        with FaceDetector() as detector:
            result = detector.detect(jpeg_bytes)
    """

    def __init__(self) -> None:
        model_path = _ensure_model()

        options = mp_vision.FaceDetectorOptions(
            base_options=mp_python.BaseOptions(model_asset_path=model_path),
            min_detection_confidence=settings.max_detection_confidence,
        )
        self._detector = mp_vision.FaceDetector.create_from_options(options)
        logger.info(
            "FaceDetector initialised (min_confidence=%.2f)",
            settings.max_detection_confidence,
        )

    def detect(self, frame_bytes: bytes) -> DetectionOutput:
        """
        Accepts raw JPEG/PNG bytes, runs face detection, and returns
        a DetectionOutput. Never raises — errors are caught and logged,
        returning a no-detection result instead.
        """
        try:
            image = Image.open(io.BytesIO(frame_bytes)).convert("RGB")
        except Exception as exc:
            logger.warning("Failed to decode frame bytes: %s", exc)
            return DetectionOutput(face_detected=False)

        frame_width, frame_height = image.size
        rgb_array = np.asarray(image, dtype=np.uint8)

        try:
            mp_image = mp_vision.ImageFormat.SRGB
            mediapipe_image = mp_python.image.Image(
                image_format=mp_image,
                data=rgb_array,
            )
            results = self._detector.detect(mediapipe_image)
        except Exception as exc:
            logger.warning("MediaPipe detection failed: %s", exc)
            return DetectionOutput(face_detected=False)

        if not results.detections:
            logger.debug("No face detected in frame (%dx%d)", frame_width, frame_height)
            return DetectionOutput(face_detected=False)

        # Assignment assumes only one face — take the first detection
        detection = results.detections[0]
        confidence = detection.categories[0].score

        bbox = detection.bounding_box

        x = max(0, bbox.origin_x)
        y = max(0, bbox.origin_y)
        width = min(bbox.width, frame_width - x)
        height = min(bbox.height, frame_height - y)

        logger.debug(
            "Face detected: box=(%d,%d,%d,%d) confidence=%.2f",
            x, y, width, height, confidence,
        )

        return DetectionOutput(
            face_detected=True,
            x=x,
            y=y,
            width=width,
            height=height,
            confidence=confidence,
            frame_width=frame_width,
            frame_height=frame_height,
        )

    def close(self) -> None:
        self._detector.close()
        logger.info("FaceDetector closed")

    def __enter__(self) -> "FaceDetector":
        return self

    def __exit__(self, *_) -> None:
        self.close()


_detector: FaceDetector | None = None


def get_detector() -> FaceDetector:
    global _detector
    if _detector is None:
        _detector = FaceDetector()
    return _detector


def shutdown_detector() -> None:
    global _detector
    if _detector is not None:
        _detector.close()
        _detector = None