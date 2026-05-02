import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, Index, Integer, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class ROIRecord(Base):
    """
    Stores every face detection event captured from the video stream.

    Each row represents one frame where a face was detected, recording
    the bounding box coordinates, detection confidence, and which
    streaming session it belongs to.
    """

    __tablename__ = "roi_records"

    # --- Primary key --------------------------------------------------
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        nullable=False,
    )

    # --- Session identification ---------------------------------------
    session_id: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        index=True,
        comment="Groups all detections belonging to one streaming session",
    )

    # --- Bounding box (axis-aligned, pixel coordinates) ---------------
    roi_x: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment="Left edge of bounding box in pixels",
    )
    roi_y: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment="Top edge of bounding box in pixels",
    )
    roi_width: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment="Width of bounding box in pixels",
    )
    roi_height: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment="Height of bounding box in pixels",
    )

    # --- Frame metadata -----------------------------------------------
    frame_width: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment="Full width of the source frame in pixels",
    )
    frame_height: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment="Full height of the source frame in pixels",
    )
    confidence: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        comment="Detection confidence score returned by MediaPipe (0.0 - 1.0)",
    )

    # --- Timestamps ---------------------------------------------------
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        comment="UTC timestamp when this detection was recorded",
    )

    # --- Composite index for efficient session queries ----------------
    __table_args__ = (
        Index("ix_roi_records_session_detected", "session_id", "detected_at"),
    )

    def __repr__(self) -> str:
        return (
            f"<ROIRecord id={self.id} session={self.session_id} "
            f"box=({self.roi_x},{self.roi_y},{self.roi_width},{self.roi_height}) "
            f"confidence={self.confidence:.2f}>"
        )