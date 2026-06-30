"""Shared pytest fixtures."""

from __future__ import annotations

import os
from collections.abc import AsyncIterator, Iterator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.pool import NullPool, StaticPool

from eka.api.app import create_app
from eka.core.config import Settings, get_settings
from eka.infrastructure.database.engine import Database
from eka.infrastructure.repositories import SqlAlchemyDocumentRepository


@pytest.fixture
def settings() -> Iterator[Settings]:
    """Provide isolated test settings and clear the global cache around it."""
    get_settings.cache_clear()
    test_settings = Settings(environment="test", debug=True, log_json=False)
    yield test_settings
    get_settings.cache_clear()


@pytest_asyncio.fixture
async def client(settings: Settings, database: Database) -> AsyncIterator[AsyncClient]:
    """Async HTTP client wired to the ASGI app with an in-memory container."""
    from tests.support.container import build_test_container

    container = build_test_container(settings, database)
    app = create_app(settings, container=container)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac


@pytest_asyncio.fixture
async def database() -> AsyncIterator[Database]:
    """An isolated database with a freshly created schema.

    Locally this is in-memory SQLite (``StaticPool`` keeps a single connection so
    the in-memory database survives for the fixture's lifetime). In CI, setting
    ``EKA_TEST_DATABASE_URL`` to a PostgreSQL DSN runs the exact same tests
    against a real PostgreSQL instance, recreating the schema per test.
    """
    test_db_url = os.environ.get("EKA_TEST_DATABASE_URL")
    if test_db_url:
        db = Database(test_db_url, engine_kwargs={"poolclass": NullPool})
        await db.drop_all()
        await db.create_all()
        yield db
        await db.drop_all()
        await db.dispose()
    else:
        db = Database(
            "sqlite+aiosqlite:///:memory:",
            engine_kwargs={
                "poolclass": StaticPool,
                "connect_args": {"check_same_thread": False},
            },
        )
        await db.create_all()
        yield db
        await db.dispose()


@pytest.fixture
def document_repository(database: Database) -> SqlAlchemyDocumentRepository:
    """A document repository bound to the in-memory database."""
    return SqlAlchemyDocumentRepository(database.session_factory)
