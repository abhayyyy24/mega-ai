from fastapi import APIRouter

from app.api.routes import ingest, stream, roi

router = APIRouter()

router.include_router(ingest.router, tags=["Ingest"])
router.include_router(stream.router, tags=["Stream"])
router.include_router(roi.router, tags=["ROI"])