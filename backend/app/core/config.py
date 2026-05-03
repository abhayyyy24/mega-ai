from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Application
    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    debug: bool = False

    # Database
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_user: str = "megaai"
    postgres_password: str = "megaai_secret"
    postgres_db: str = "megaai_db"
    database_url: str = "postgresql+asyncpg://megaai:megaai_secret@localhost:5432/megaai_db"

    # CORS
    allowed_origins: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    # Detection
    max_detection_confidence: float = 0.5

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_file_required=False,
        case_sensitive=False,
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()