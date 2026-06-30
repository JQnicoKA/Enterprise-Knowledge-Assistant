"""Integration tests for the Database engine helper."""

from __future__ import annotations

import pytest

from eka.infrastructure.database.engine import Database

pytestmark = pytest.mark.integration


async def test_ping_returns_true_for_live_db(database: Database) -> None:
    assert await database.ping() is True


async def test_ping_returns_false_for_unreachable_db() -> None:
    db = Database("postgresql+asyncpg://eka:eka@127.0.0.1:1/nonexistent")
    try:
        assert await db.ping() is False
    finally:
        await db.dispose()
