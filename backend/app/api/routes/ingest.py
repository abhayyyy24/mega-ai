import uuid
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.db.database import AsyncSessionLocal
from app.services.detection import get_detector
from app.services.drawing import get_drawer
from app.services.roi_service import save_roi
from app.schemas.roi import DetectionResult, BoundingBox, FrameMeta

logger = get_logger(__name__)

router = APIRouter()

processed_frames: dict[str, bytes] = {}


@router.websocket("/ws/ingest/{session_id}")
async def ingest_feed(
    websocket: WebSocket,
    session_id: str,
) -> None:
    await websocket.accept()
    logger.info("Ingest WebSocket connected session=%s", session_id)

    detector = get_detector()
    drawer = get_drawer()

    try:
        while True:
            frame_bytes = await websocket.receive_bytes()

            if not frame_bytes:
                continue

            detection = detector.detect(frame_bytes)
            processed = drawer.draw(frame_bytes, detection)
            processed_frames[session_id] = processed

            # Fresh session per frame so commits don't hang
            if detection.face_detected:
                async with AsyncSessionLocal() as db:
                    try:
                        await save_roi(db, detection, session_id)
                        await db.commit()
                    except Exception as exc:
                        await db.rollback()
                        logger.error("Failed to save ROI: %s", exc)

            result = DetectionResult(
                face_detected=detection.face_detected,
                session_id=session_id,
                bounding_box=BoundingBox(
                    x=detection.x,
                    y=detection.y,
                    width=detection.width,
                    height=detection.height,
                ) if detection.face_detected else None,
                confidence=detection.confidence,
                frame_meta=FrameMeta(
                    frame_width=detection.frame_width,
                    frame_height=detection.frame_height,
                ) if detection.face_detected else None,
            )

            await websocket.send_json(result.model_dump())

    except WebSocketDisconnect:
        logger.info("Ingest WebSocket disconnected session=%s", session_id)
        processed_frames.pop(session_id, None)

    except Exception as exc:
        logger.error("Unexpected error in ingest WebSocket session=%s: %s", session_id, exc)
        await websocket.close(code=1011)
        processed_frames.pop(session_id, None)