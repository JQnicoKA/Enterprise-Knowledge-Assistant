"""Integration tests for API-key auth and rate limiting at the HTTP layer."""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from eka.api.app import create_app
from eka.api.security import API_KEY_HEADER
from eka.core.config import Settings
from eka.infrastructure.database.engine import Database
from tests.support.container import build_test_container

pytestmark = pytest.mark.integration


@pytest_asyncio.fixture
async def secure_client(database: Database) -> AsyncIterator[AsyncClient]:
    settings = Settings(
        environment="test",
        log_json=False,
        security={"api_keys": ["secret-key"], "rate_limit_per_minute": 2},  # type: ignore[arg-type]
    )
    container = build_test_container(settings, database)
    app = create_app(settings, container=container)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as ac:
        yield ac


async def test_request_without_api_key_is_unauthorized(secure_client: AsyncClient) -> None:
    response = await secure_client.post("/api/v1/ask", json={"question": "hi"})
    assert response.status_code == 401
    assert response.json()["code"] == "unauthorized"


async def test_request_with_valid_api_key_passes_auth(secure_client: AsyncClient) -> None:
    response = await secure_client.post(
        "/api/v1/ask",
        json={"question": "hi"},
        headers={API_KEY_HEADER: "secret-key"},
    )
    # Auth passed (no documents ingested -> graceful "no information" answer).
    assert response.status_code == 200


async def test_rate_limit_returns_429(secure_client: AsyncClient) -> None:
    headers = {API_KEY_HEADER: "secret-key"}
    assert (await secure_client.post("/api/v1/reindex", headers=headers)).status_code == 200
    assert (await secure_client.post("/api/v1/reindex", headers=headers)).status_code == 200
    third = await secure_client.post("/api/v1/reindex", headers=headers)
    assert third.status_code == 429
    assert third.json()["code"] == "rate_limited"


async def test_health_is_not_protected(secure_client: AsyncClient) -> None:
    assert (await secure_client.get("/health")).status_code == 200
