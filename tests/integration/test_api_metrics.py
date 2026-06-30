"""Integration tests for the Prometheus /metrics endpoint."""

from __future__ import annotations

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.integration

_MARKDOWN = "# France\n\nThe capital of France is Paris. Paris is a major city."


async def test_metrics_endpoint_exposes_instrumented_series(client: AsyncClient) -> None:
    # Exercise ingestion + a question so the relevant series are populated.
    ingest = await client.post(
        "/api/v1/documents",
        json={"source_type": "markdown", "text": _MARKDOWN, "title": "France"},
    )
    assert ingest.status_code == 201
    ask = await client.post("/api/v1/ask", json={"question": "capital of France?", "top_k": 3})
    assert ask.status_code == 200

    response = await client.get("/metrics")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")

    body = response.text
    for series in (
        "eka_http_requests_total",
        "eka_rag_questions_total",
        "eka_embedding_duration_seconds",
        "eka_retrieval_duration_seconds",
        "eka_llm_request_duration_seconds",
        "eka_llm_tokens_total",
        "eka_ingested_documents_total",
    ):
        assert series in body


async def test_metrics_records_errors(client: AsyncClient) -> None:
    # Trigger a 404 domain error, then confirm the error counter is exported.
    missing = await client.get("/api/v1/documents/00000000-0000-0000-0000-000000000000")
    assert missing.status_code == 404

    body = (await client.get("/metrics")).text
    assert "eka_errors_total" in body
