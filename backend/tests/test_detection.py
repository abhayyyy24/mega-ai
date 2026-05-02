import io
import pytest
from PIL import Image

from app.services.detection import FaceDetector, DetectionOutput


def make_blank_frame(width: int = 320, height: int = 240) -> bytes:
    """Creates a blank white JPEG frame for testing."""
    image = Image.new("RGB", (width, height), color=(255, 255, 255))
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG")
    return buffer.getvalue()


def make_corrupted_frame() -> bytes:
    """Returns invalid bytes that cannot be decoded as an image."""
    return b"not_a_valid_image_000"


class TestFaceDetector:

    def test_detector_initialises(self):
        detector = FaceDetector()
        assert detector is not None
        detector.close()

    def test_returns_detection_output_on_blank_frame(self):
        detector = FaceDetector()
        frame = make_blank_frame()
        result = detector.detect(frame)
        assert isinstance(result, DetectionOutput)
        assert result.face_detected is False
        detector.close()

    def test_no_face_on_blank_frame(self):
        detector = FaceDetector()
        frame = make_blank_frame()
        result = detector.detect(frame)
        assert result.face_detected is False
        assert result.x is None
        assert result.y is None
        assert result.width is None
        assert result.height is None
        assert result.confidence is None
        detector.close()

    def test_corrupted_frame_does_not_raise(self):
        detector = FaceDetector()
        result = detector.detect(make_corrupted_frame())
        assert isinstance(result, DetectionOutput)
        assert result.face_detected is False
        detector.close()

    def test_empty_bytes_does_not_raise(self):
        detector = FaceDetector()
        result = detector.detect(b"")
        assert result.face_detected is False
        detector.close()

    def test_context_manager(self):
        with FaceDetector() as detector:
            frame = make_blank_frame()
            result = detector.detect(frame)
            assert isinstance(result, DetectionOutput)

    def test_bounding_box_within_frame_bounds(self):
        """
        If a face is detected, the bounding box must not exceed
        the frame dimensions.
        """
        detector = FaceDetector()
        frame = make_blank_frame(width=640, height=480)
        result = detector.detect(frame)
        if result.face_detected:
            assert result.x >= 0
            assert result.y >= 0
            assert result.x + result.width <= 640
            assert result.y + result.height <= 480
        detector.close()