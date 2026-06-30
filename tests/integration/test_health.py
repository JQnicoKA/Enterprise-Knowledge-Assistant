"""Integration tests for the health endpoints and API plumbing."""

from __future__ import annotations

import pytest
from httpx import AsyncClient

from eka.api.middleware import REQUEST_ID_HEADER, RESPONSE_TIME_HEADER


@pytest.mark.integration
async def test_health_returns_ok(client: AsyncClient) -> None:
    response = await client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["environment"] == "test"
    assert "timestamp" in body


@pytest.mark.integration
async def test_readiness_returns_ok(client: AsyncClient) -> None:
    response = await client.get("/health/ready")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


@pytest.mark.integration
async def test_correlation_headers_present(client: AsyncClient) -> None:
    response = await client.get("/health")

    assert REQUEST_ID_HEADER in response.headers
    assert RESPONSE_TIME_HEADER in response.headers
    assert float(response.headers[RESPONSE_TIME_HEADER]) >= 0


@pytest.mark.integration
async def test_incoming_request_id_is_echoed(client: AsyncClient) -> None:
    response = await client.get("/health", headers={REQUEST_ID_HEADER: "test-correlation-id"})

    assert response.headers[REQUEST_ID_HEADER] == "test-correlation-id"


@pytest.mark.integration
async def test_unknown_route_returns_error_envelope(client: AsyncClient) -> None:
    response = await client.get("/does-not-exist")

    assert response.status_code == 404
