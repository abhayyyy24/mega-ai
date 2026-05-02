from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


# --- Engine -----------------------------------------------------------

engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,        # logs all SQL when DEBUG=true
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,         # drops stale connections automatically
)


# --- Session factory --------------------------------------------------

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,     # avoids lazy-load errors after commit
    autocommit=False,
    autoflush=False,
)


# --- Base class for all ORM models ------------------------------------

class Base(DeclarativeBase):
    pass


# --- Dependency for FastAPI routes ------------------------------------

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# --- Startup / shutdown helpers called from main.py ------------------

async def connect_db() -> None:
    logger.info("Connecting to database at %s", settings.postgres_host)
    # Verify connectivity by acquiring and releasing a connection
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database connection established")


async def disconnect_db() -> None:
    logger.info("Closing database connection pool")
    await engine.dispose()
    logger.info("Database connection pool closed")