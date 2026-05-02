from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.db.models import ROIRecord
from app.schemas.roi import ROIListResponse, ROIRecordResponse, ROIQueryParams
from app.services.detection import DetectionOutput

logger = get_logger(__name__)


async def save_roi(
    session: AsyncSession,
    detection: DetectionOutput,
    session_id: str,
) -> ROIRecord | None:
    """
    Persists a detection result to the database.
    Returns None silently if no face was detected in this frame.

    Args:
        session:    AsyncSession from the FastAPI dependency.
        detection:  DetectionOutput from FaceDetector.detect().
        session_id: Streaming session identifier.

    Returns:
        The saved ROIRecord ORM instance, or None.
    """
    if not detection.face_detected:
        return None

    record = ROIRecord(
        session_id=session_id,
        roi_x=detection.x,
        roi_y=detection.y,
        roi_width=detection.width,
        roi_height=detection.height,
        frame_width=detection.frame_width,
        frame_height=detection.frame_height,
        confidence=detection.confidence,
    )

    session.add(record)
    await session.flush()

    logger.debug(
        "Saved ROI record id=%s session=%s confidence=%.2f",
        record.id,
        session_id,
        detection.confidence,
    )

    return record


async def get_roi_list(
    session: AsyncSession,
    params: ROIQueryParams,
) -> ROIListResponse:
    """
    Returns a paginated list of ROI records for a given session.

    Args:
        session: AsyncSession from the FastAPI dependency.
        params:  Validated query parameters.

    Returns:
        ROIListResponse with pagination metadata and records.
    """
    offset = (params.page - 1) * params.page_size

    # Total count for pagination metadata
    count_stmt = (
        select(func.count())
        .select_from(ROIRecord)
        .where(ROIRecord.session_id == params.session_id)
    )
    total: int = await session.scalar(count_stmt) or 0

    # Paginated records ordered by detection time ascending
    records_stmt = (
        select(ROIRecord)
        .where(ROIRecord.session_id == params.session_id)
        .order_by(ROIRecord.detected_at.asc())
        .offset(offset)
        .limit(params.page_size)
    )
    result = await session.execute(records_stmt)
    records = result.scalars().all()

    return ROIListResponse(
        session_id=params.session_id,
        total=total,
        page=params.page,
        page_size=params.page_size,
        records=[ROIRecordResponse.from_orm_model(r) for r in records],
    )