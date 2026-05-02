import io
from PIL import Image, ImageDraw, ImageFont

from app.core.logging import get_logger
from app.services.detection import DetectionOutput

logger = get_logger(__name__)

# --- Drawing constants ------------------------------------------------

BOX_COLOR = (0, 255, 0)        # Green RGB
BOX_THICKNESS = 3              # Border line width in pixels
LABEL_TEXT = "Face"
LABEL_COLOR = (0, 255, 0)      # Green RGB
LABEL_BG_COLOR = (0, 0, 0)     # Black background behind label
TEXT_PADDING = 4               # Pixels of padding around label text
OUTPUT_QUALITY = 85            # JPEG output quality (0-95)


# --- Drawing service --------------------------------------------------

class FrameDrawer:
    """
    Draws an axis-aligned bounding box rectangle on a frame using
    Pillow. No OpenCV is used anywhere in this module.

    The rectangle is drawn directly on the decoded PIL Image and
    re-encoded to JPEG bytes for WebSocket transmission.
    """

    def draw(
        self,
        frame_bytes: bytes,
        detection: DetectionOutput,
    ) -> bytes:
        """
        Draws a bounding box on the frame if a face was detected.
        Returns the frame as JPEG bytes regardless — unmodified if
        no face was detected.

        Args:
            frame_bytes:  Raw image bytes (JPEG or PNG) from the client.
            detection:    DetectionOutput from FaceDetector.detect().

        Returns:
            JPEG bytes of the processed frame.
        """
        try:
            image = Image.open(io.BytesIO(frame_bytes)).convert("RGB")
        except Exception as exc:
            logger.warning("FrameDrawer failed to decode frame: %s", exc)
            return frame_bytes

        if detection.face_detected:
            image = self._draw_bounding_box(image, detection)

        return self._encode_to_jpeg(image)

    def _draw_bounding_box(
        self,
        image: Image.Image,
        detection: DetectionOutput,
    ) -> Image.Image:
        """
        Draws the axis-aligned minimal bounding box rectangle and
        a small label on the PIL image in-place.

        Args:
            image:      PIL Image in RGB mode.
            detection:  Validated DetectionOutput with face coordinates.

        Returns:
            The same PIL Image with the rectangle drawn onto it.
        """
        draw = ImageDraw.Draw(image)

        x = detection.x
        y = detection.y
        x2 = x + detection.width
        y2 = y + detection.height

        # Draw the axis-aligned bounding box rectangle
        # Pillow's rectangle() draws a filled or outlined rectangle
        # We draw BOX_THICKNESS as stacked rectangles to simulate line width
        for offset in range(BOX_THICKNESS):
            draw.rectangle(
                [x - offset, y - offset, x2 + offset, y2 + offset],
                outline=BOX_COLOR,
            )

        # Draw label background and text above the box
        self._draw_label(draw, x, y, detection.confidence)

        return image

    def _draw_label(
        self,
        draw: ImageDraw.ImageDraw,
        x: int,
        y: int,
        confidence: float | None,
    ) -> None:
        """
        Draws a small label showing 'Face' and confidence score
        just above the bounding box top-left corner.

        Args:
            draw:       Active ImageDraw instance.
            x:          Left edge of the bounding box.
            y:          Top edge of the bounding box.
            confidence: Detection confidence score or None.
        """
        confidence_str = f"{confidence:.0%}" if confidence is not None else ""
        label = f"{LABEL_TEXT} {confidence_str}".strip()

        # Use default PIL bitmap font — no font file dependency
        try:
            font = ImageFont.load_default()
        except Exception:
            font = None

        # Calculate text bounding box for background rectangle
        if font:
            bbox = draw.textbbox((0, 0), label, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
        else:
            text_width, text_height = len(label) * 6, 11

        label_x = x
        label_y = max(0, y - text_height - TEXT_PADDING * 2 - BOX_THICKNESS)

        # Draw solid background rectangle behind text
        draw.rectangle(
            [
                label_x,
                label_y,
                label_x + text_width + TEXT_PADDING * 2,
                label_y + text_height + TEXT_PADDING * 2,
            ],
            fill=LABEL_BG_COLOR,
        )

        # Draw label text on top of background
        draw.text(
            (label_x + TEXT_PADDING, label_y + TEXT_PADDING),
            label,
            fill=LABEL_COLOR,
            font=font,
        )

    def _encode_to_jpeg(self, image: Image.Image) -> bytes:
        """
        Encodes a PIL Image to JPEG bytes for WebSocket transmission.

        Args:
            image: PIL Image in RGB mode.

        Returns:
            JPEG-encoded bytes.
        """
        buffer = io.BytesIO()
        image.save(buffer, format="JPEG", quality=OUTPUT_QUALITY, optimize=True)
        return buffer.getvalue()


# --- Module-level singleton -------------------------------------------

_drawer: FrameDrawer | None = None


def get_drawer() -> FrameDrawer:
    global _drawer
    if _drawer is None:
        _drawer = FrameDrawer()
    return _drawer