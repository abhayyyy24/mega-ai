import io
from dataclasses import dataclass

import mediapipe as mp
import numpy as np
from PIL import Image

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


# --- Result dataclass -------------------------------------------------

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


# --- Detector ---------------------------------------------------------

class FaceDetector:
    """
    Wraps MediaPipe FaceDetection to provide per-frame detection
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
        self._face_detection = mp.solutions.face_detection.FaceDetection(
            model_selection=0,                          # 0 = short-range (≤2m), best for webcams
            min_detection_confidence=settings.max_detection_confidence,
        )
        logger.info(
            "FaceDetector initialised (min_confidence=%.2f)",
            settings.max_detection_confidence,
        )

    def detect(self, frame_bytes: bytes) -> DetectionOutput:
        """
        Accepts raw JPEG/PNG bytes, runs face detection, and returns
        a DetectionOutput. Never raises — errors are caught and logged,
        returning a no-detection result instead.

        Args:
            frame_bytes: Raw image bytes from the WebSocket frame.

        Returns:
            DetectionOutput with face_detected=False if no face found
            or if an error occurs.
        """
        try:
            image = Image.open(io.BytesIO(frame_bytes)).convert("RGB")
        except Exception as exc:
            logger.warning("Failed to decode frame bytes: %s", exc)
            return DetectionOutput(face_detected=False)

        frame_width, frame_height = image.size
        rgb_array = np.asarray(image, dtype=np.uint8)

        try:
            results = self._face_detection.process(rgb_array)
        except Exception as exc:
            logger.warning("MediaPipe detection failed: %s", exc)
            return DetectionOutput(face_detected=False)

        if not results.detections:
            logger.debug("No face detected in frame (%dx%d)", frame_width, frame_height)
            return DetectionOutput(face_detected=False)

        # Assignment assumes only one face — take the first detection
        detection = results.detections[0]
        confidence = detection.score[0]

        bbox = detection.location_data.relative_bounding_box

        # MediaPipe returns normalised coords (0.0–1.0) — convert to pixels
        x = max(0, int(bbox.xmin * frame_width))
        y = max(0, int(bbox.ymin * frame_height))
        width = int(bbox.width * frame_width)
        height = int(bbox.height * frame_height)

        # Clamp so box never exceeds frame boundaries
        width = min(width, frame_width - x)
        height = min(height, frame_height - y)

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
        self._face_detection.close()
        logger.info("FaceDetector closed")

    def __enter__(self) -> "FaceDetector":
        return self

    def __exit__(self, *_) -> None:
        self.close()


# --- Module-level singleton -------------------------------------------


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