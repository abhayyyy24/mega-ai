from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.db.database import get_db
from app.schemas.roi import ROIListResponse, ROIQueryParams
from app.services.roi_service import get_roi_list

logger = get_logger(__name__)

router = APIRouter()


@router.get(
    "/roi",
    response_model=ROIListResponse,
    status_code=status.HTTP_200_OK,
    summary="Get ROI records for a session",
    description=(
        "Returns a paginated list of face detection bounding box records "
        "for a given streaming session ordered by detection time ascending."
    ),
)
async def list_roi_records(
    session_id: str = Query(
        ...,
        min_length=1,
        max_length=64,
        description="Streaming session identifier",
    ),
    page: int = Query(
        default=1,
        ge=1,
        description="Page number (1-indexed)",
    ),
    page_size: int = Query(
        default=50,
        ge=1,
        le=200,
        description="Number of records per page",
    ),
    db: AsyncSession = Depends(get_db),
) -> ROIListResponse:
    """
    REST endpoint to retrieve stored ROI detection records.

    Returns bounding box coordinates, confidence scores, and frame
    metadata for every frame where a face was detected in the given
    session. Supports pagination via page and page_size query params.

    URL: GET /roi?session_id=<id>&page=1&page_size=50
    """
    params = ROIQueryParams(
        session_id=session_id,
        page=page,
        page_size=page_size,
    )

    try:
        response = await get_roi_list(db, params)
    except Exception as exc:
        logger.error(
            "Failed to fetch ROI records session=%s: %s",
            session_id,
            exc,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve ROI records",
        )

    if response.total == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No ROI records found for session '{session_id}'",
        )

    logger.info(
        "Served ROI records session=%s page=%d total=%d",
        session_id,
        page,
        response.total,
    )

    return response


@router.get(
    "/roi/sessions",
    status_code=status.HTTP_200_OK,
    summary="List all sessions that have ROI records",
)
async def list_sessions(
    db: AsyncSession = Depends(get_db),
) -> dict:
    """
    Returns a list of all unique session IDs that have at least
    one ROI record stored in the database.

    Useful for the frontend to populate a session picker dropdown
    or for debugging purposes.

    URL: GET /roi/sessions
    """
    from sqlalchemy import select, distinct
    from app.db.models import ROIRecord

    try:
        stmt = select(distinct(ROIRecord.session_id)).order_by(
            ROIRecord.session_id
        )
        result = await db.execute(stmt)
        sessions = result.scalars().all()
    except Exception as exc:
        logger.error("Failed to fetch sessions: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve sessions",
        )

    return {"sessions": sessions, "total": len(sessions)}