"""Quản lý kết nối Async SQLAlchemy tới PostgreSQL (Supabase)."""

from collections.abc import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings


class Base(DeclarativeBase):
    """Base class cho tất cả ORM models ở các module."""


_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


def get_engine() -> AsyncEngine | None:
    global _engine, _session_factory
    settings = get_settings()
    if not settings.database_url:
        return None
    if _engine is None:
        _engine = create_async_engine(settings.database_url, echo=False, pool_pre_ping=True)
        _session_factory = async_sessionmaker(_engine, expire_on_commit=False)
    return _engine


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Dependency cung cấp AsyncSession cho các FastAPI endpoints."""
    if _session_factory is None:
        get_engine()
    if _session_factory is None:
        raise RuntimeError(
            "DATABASE_URL chưa được cấu hình trong backend/.env"
        )
    async with _session_factory() as session:
        yield session
