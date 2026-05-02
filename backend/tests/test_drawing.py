import io
import pytest
from PIL import Image

from app.services.drawing import FrameDrawer
from app.services.detection import DetectionOutput


def make_blank_frame(width: int = 320, height: int = 240) -> bytes:
    image = Image.new("RGB", (width, height), color=(200, 200, 200))
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG")
    return buffer.getvalue()


def make_detection(
    face_detected: bool = True,
    x: int = 50,
    y: int = 50,
    width: int = 100,
    height: int = 100,
    confidence: float = 0.95,
    frame_width: int = 320,
    frame_height: int = 240,
) -> DetectionOutput:
    if not face_detected:
        return DetectionOutput(face_detected=False)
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


class TestFrameDrawer:

    def test_returns_bytes(self):
        drawer = FrameDrawer()
        frame = make_blank_frame()
        detection = make_detection(face_detected=False)
        result = drawer.draw(frame, detection)
        assert isinstance(result, bytes)
        assert len(result) > 0

    def test_output_is_valid_jpeg(self):
        drawer = FrameDrawer()
        frame = make_blank_frame()
        detection = make_detection(face_detected=False)
        result = drawer.draw(frame, detection)
        image = Image.open(io.BytesIO(result))
        assert image.format == "JPEG"

    def test_draws_on_face_detected(self):
        drawer = FrameDrawer()
        frame = make_blank_frame()
        detection = make_detection(face_detected=True)
        result = drawer.draw(frame, detection)
        assert isinstance(result, bytes)
        image = Image.open(io.BytesIO(result))
        assert image.size == (320, 240)

    def test_no_draw_on_no_detection(self):
        drawer = FrameDrawer()
        frame = make_blank_frame()
        detection = make_detection(face_detected=False)
        result = drawer.draw(frame, detection)
        image = Image.open(io.BytesIO(result))
        assert image.size == (320, 240)

    def test_corrupted_frame_returns_original(self):
        drawer = FrameDrawer()
        bad_frame = b"not_an_image"
        detection = make_detection(face_detected=True)
        result = drawer.draw(bad_frame, detection)
        assert result == bad_frame

    def test_face_at_top_edge_does_not_raise(self):
        """Label rendering must not crash when face is at y=0."""
        drawer = FrameDrawer()
        frame = make_blank_frame()
        detection = make_detection(face_detected=True, x=10, y=0)
        result = drawer.draw(frame, detection)
        assert isinstance(result, bytes)

    def test_face_at_frame_boundary_does_not_raise(self):
        """Bounding box at frame edge must not raise."""
        drawer = FrameDrawer()
        frame = make_blank_frame(width=320, height=240)
        detection = make_detection(
            face_detected=True,
            x=260,
            y=190,
            width=60,
            height=50,
            frame_width=320,
            frame_height=240,
        )
        result = drawer.draw(frame, detection)
        assert isinstance(result, bytes)