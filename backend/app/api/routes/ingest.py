import uuid
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.db.database import get_db
from app.services.detection import get_detector
from app.services.drawing import get_drawer
from app.services.roi_service import save_roi
from app.schemas.roi import DetectionResult, BoundingBox, FrameMeta

logger = get_logger(__name__)

router = APIRouter()

# In-memory store of processed frames keyed by session_id
# Routes in stream.py read from this dict to serve the processed feed
processed_frames: dict[str, bytes] = {}


@router.websocket("/ws/ingest/{session_id}")
async def ingest_feed(
    websocket: WebSocket,
    session_id: str,
    db: AsyncSession = Depends(get_db),
) -> None:
    """
    WebSocket endpoint that accepts raw video frames from the frontend.

    Workflow per frame:
        1. Receive raw JPEG bytes from client
        2. Run face detection via MediaPipe
        3. Draw bounding box via Pillow
        4. Store processed frame in memory for the stream endpoint
        5. Persist ROI to database if face detected
        6. Send DetectionResult JSON back to client

    URL: ws://host/ws/ingest/{session_id}
    """
    await websocket.accept()
    logger.info("Ingest WebSocket connected session=%s", session_id)

    detector = get_detector()
    drawer = get_drawer()

    try:
        while True:
            # Receive raw frame bytes from the frontend webcam capture
            frame_bytes = await websocket.receive_bytes()

            if not frame_bytes:
                logger.warning("Received empty frame session=%s", session_id)
                continue

            # Run face detection — never raises, returns DetectionOutput
            detection = detector.detect(frame_bytes)

            # Draw bounding box on frame if face detected
            processed = drawer.draw(frame_bytes, detection)

            # Store processed frame so stream endpoint can serve it
            processed_frames[session_id] = processed

            # Persist to DB if face was detected
            await save_roi(db, detection, session_id)

            # Build and send detection metadata back to client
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
        # Clean up frame buffer for this session
        processed_frames.pop(session_id, None)

    except Exception as exc:
        logger.error(
            "Unexpected error in ingest WebSocket session=%s: %s",
            session_id,
            exc,
        )
        await websocket.close(code=1011)
        processed_frames.pop(session_id, None)