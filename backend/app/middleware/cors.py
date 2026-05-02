from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings

settings = get_settings()


def register_cors(app: FastAPI) -> None:
    """
    Registers CORS middleware on the FastAPI application.

    Origins are driven entirely by the ALLOWED_ORIGINS env var so
    no code changes are needed between development and production.
    """
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization"],
    )