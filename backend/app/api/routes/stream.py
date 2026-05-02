import asyncio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException, status
from fastapi.responses import Response

from app.core.logging import get_logger
from app.api.routes.ingest import processed_frames

logger = get_logger(__name__)

router = APIRouter()

STREAM_FPS = 30
FRAME_INTERVAL = 1.0 / STREAM_FPS


@router.websocket("/ws/stream/{session_id}")
async def stream_feed(
    websocket: WebSocket,
    session_id: str,
) -> None:
    """
    WebSocket endpoint that serves processed frames to the frontend.

    Reads the latest processed frame for the given session from the
    in-memory buffer populated by the ingest endpoint and pushes it
    to the client at a fixed interval.

    URL: ws://host/ws/stream/{session_id}
    """
    await websocket.accept()
    logger.info("Stream WebSocket connected session=%s", session_id)

    try:
        while True:
            frame = processed_frames.get(session_id)

            if frame is None:
                # No frame available yet — wait briefly and retry
                await asyncio.sleep(0.05)
                continue

            await websocket.send_bytes(frame)
            await asyncio.sleep(FRAME_INTERVAL)

    except WebSocketDisconnect:
        logger.info("Stream WebSocket disconnected session=%s", session_id)

    except Exception as exc:
        logger.error(
            "Unexpected error in stream WebSocket session=%s: %s",
            session_id,
            exc,
        )
        await websocket.close(code=1011)


@router.get(
    "/stream/{session_id}/snapshot",
    responses={
        200: {"content": {"image/jpeg": {}}},
        404: {"description": "No frame available for this session"},
    },
    response_class=Response,
)
async def get_snapshot(session_id: str) -> Response:
    """
    REST endpoint that returns the latest processed frame as a
    static JPEG image for a given session.

    Useful for debugging, thumbnails, or clients that cannot
    use WebSockets.

    URL: GET /stream/{session_id}/snapshot
    """
    frame = processed_frames.get(session_id)

    if frame is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No processed frame available for session '{session_id}'",
        )

    return Response(
        content=frame,
        media_type="image/jpeg",
    )