"""Async database engine and session management."""

from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from eka.core.config import Settings
from eka.core.logging import get_logger
from eka.infrastructure.database.base import Base

_logger = get_logger("eka.database")


class Database:
    """Owns the async engine and a session factory.

    A single :class:`Database` is created at the composition root and shared
    across the process. Use :attr:`session_factory` to open short-lived sessions.
    """

    def __init__(
        self,
        dsn: str,
        *,
        echo: bool = False,
        engine_kwargs: dict[str, Any] | None = None,
    ) -> None:
        self._engine: AsyncEngine = create_async_engine(dsn, echo=echo, **(engine_kwargs or {}))
        self._session_factory: async_sessionmaker[AsyncSession] = async_sessionmaker(
            self._engine, expire_on_commit=False, autoflush=False
        )

    @property
    def engine(self) -> AsyncEngine:
        """The underlying async engine."""
        return self._engine

    @property
    def session_factory(self) -> async_sessionmaker[AsyncSession]:
        """Factory producing new :class:`AsyncSession` instances."""
        return self._session_factory

    async def create_all(self) -> None:
        """Create all tables from the ORM metadata (tests/local bootstrap)."""
        async with self._engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def drop_all(self) -> None:
        """Drop all tables (tests only)."""
        async with self._engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)

    async def ping(self) -> bool:
        """Return ``True`` if the database answers a trivial query."""
        try:
            async with self._engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
            return True
        except Exception as exc:
            _logger.warning("database_ping_failed", error=str(exc))
            return False

    async def dispose(self) -> None:
        """Dispose the engine and its connection pool."""
        await self._engine.dispose()


def create_database(settings: Settings) -> Database:
    """Build a :class:`Database` configured from application settings."""
    return Database(
        settings.postgres.dsn,
        echo=settings.debug,
        engine_kwargs={
            "pool_pre_ping": True,
            "pool_size": settings.postgres.pool_size,
            "max_overflow": settings.postgres.max_overflow,
        },
    )


__all__ = ["Database", "create_database"]
