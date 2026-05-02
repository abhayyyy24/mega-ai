import uuid
from datetime import datetime

from pydantic import BaseModel, Field, ConfigDict


# --- Bounding Box -----------------------------------------------------

class BoundingBox(BaseModel):
    """Axis-aligned minimal bounding box in pixel coordinates."""

    x: int = Field(..., ge=0, description="Left edge of bounding box in pixels")
    y: int = Field(..., ge=0, description="Top edge of bounding box in pixels")
    width: int = Field(..., gt=0, description="Width of bounding box in pixels")
    height: int = Field(..., gt=0, description="Height of bounding box in pixels")


# --- Frame Metadata ---------------------------------------------------

class FrameMeta(BaseModel):
    """Metadata about the source frame a detection came from."""

    frame_width: int = Field(..., gt=0, description="Full width of source frame in pixels")
    frame_height: int = Field(..., gt=0, description="Full height of source frame in pixels")


# --- WebSocket Payloads -----------------------------------------------

class DetectionResult(BaseModel):
    """
    Sent back to the frontend over the stream WebSocket alongside
    each processed frame. Contains the ROI so the frontend can
    optionally render its own overlay or display coordinates.
    """

    face_detected: bool
    session_id: str
    bounding_box: BoundingBox | None = None
    confidence: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Detection confidence score (0.0 - 1.0)",
    )
    frame_meta: FrameMeta | None = None


# --- REST Response Schemas --------------------------------------------

class ROIRecordResponse(BaseModel):
    """Single ROI detection record returned by the REST endpoint."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    session_id: str
    bounding_box: BoundingBox
    frame_meta: FrameMeta
    confidence: float
    detected_at: datetime

    @classmethod
    def from_orm_model(cls, record) -> "ROIRecordResponse":
        return cls(
            id=record.id,
            session_id=record.session_id,
            bounding_box=BoundingBox(
                x=record.roi_x,
                y=record.roi_y,
                width=record.roi_width,
                height=record.roi_height,
            ),
            frame_meta=FrameMeta(
                frame_width=record.frame_width,
                frame_height=record.frame_height,
            ),
            confidence=record.confidence,
            detected_at=record.detected_at,
        )


class ROIListResponse(BaseModel):
    """Paginated list of ROI records returned by the REST endpoint."""

    session_id: str
    total: int
    page: int
    page_size: int
    records: list[ROIRecordResponse]


# --- Query Params Schema ----------------------------------------------

class ROIQueryParams(BaseModel):
    """Validated query parameters for the ROI list endpoint."""

    session_id: str = Field(..., min_length=1, max_length=64)
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=50, ge=1, le=200)