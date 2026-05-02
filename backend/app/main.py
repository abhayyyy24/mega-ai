from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.logging import get_logger, setup_logging
from app.db.database import connect_db, disconnect_db
from app.api.routes import router
from app.middleware.cors import register_cors
from app.services.detection import shutdown_detector

setup_logging()
logger = get_logger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Manages startup and shutdown of shared resources.

    Startup:
        - Connect to PostgreSQL and verify connectivity
        - MediaPipe detector is initialised lazily on first frame

    Shutdown:
        - Release MediaPipe model resources
        - Dispose SQLAlchemy connection pool
    """
    logger.info("Starting MegaAI backend (env=%s)", settings.app_env)

    await connect_db()

    logger.info("Startup complete — ready to accept connections")

    yield

    logger.info("Shutting down MegaAI backend")

    shutdown_detector()
    await disconnect_db()

    logger.info("Shutdown complete")


app = FastAPI(
    title="MegaAI Face Detection API",
    description=(
        "Real-time face detection video streaming API. "
        "Accepts webcam frames over WebSocket, detects faces using MediaPipe, "
        "draws bounding boxes using Pillow, persists ROI data to PostgreSQL, "
        "and streams processed frames back to the frontend."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

register_cors(app)

app.include_router(router, prefix="/api/v1")


@app.get("/health", tags=["Health"])
async def health_check() -> JSONResponse:
    """
    Liveness check endpoint.
    Returns 200 if the application is running.
    Used by Docker healthcheck and load balancers.
    """
    return JSONResponse(
        status_code=200,
        content={
            "status": "ok",
            "env": settings.app_env,
            "version": "1.0.0",
        },
    )


@app.get("/", tags=["Health"])
async def root() -> JSONResponse:
    """Root redirect to API docs."""
    return JSONResponse(
        status_code=200,
        content={
            "message": "MegaAI Face Detection API",
            "docs": "/docs",
            "health": "/health",
        },
    )