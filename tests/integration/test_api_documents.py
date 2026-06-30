"""Integration tests for the documents + ask API (in-memory container)."""

from __future__ import annotations

import io

import docx
import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.integration

_MARKDOWN = (
    "# France\n\n"
    "The capital of France is Paris. Paris is a major European city.\n\n"
    "Bananas are an unrelated yellow fruit."
)


async def _ingest_markdown(client: AsyncClient) -> str:
    response = await client.post(
        "/api/v1/documents",
        json={"source_type": "markdown", "text": _MARKDOWN, "title": "France"},
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["indexed"] == 1
    document = body["documents"][0]
    assert document["status"] == "indexed"
    assert document["chunk_count"] >= 1
    return document["id"]


async def test_ingest_list_get_and_ask(client: AsyncClient) -> None:
    document_id = await _ingest_markdown(client)

    # List
    listing = await client.get("/api/v1/documents")
    assert listing.status_code == 200
    assert any(d["id"] == document_id for d in listing.json()["items"])

    # Get one
    detail = await client.get(f"/api/v1/documents/{document_id}")
    assert detail.status_code == 200
    assert detail.json()["title"] == "France"

    # Ask
    answer = await client.post(
        "/api/v1/ask", json={"question": "What is the capital of France?", "top_k": 3}
    )
    assert answer.status_code == 200, answer.text
    payload = answer.json()
    assert "Paris" in payload["answer"]
    assert payload["citations"]
    assert payload["citations"][0]["source"]


async def test_ask_is_served_from_cache_second_time(client: AsyncClient) -> None:
    await _ingest_markdown(client)
    q = {"question": "capital of France?", "top_k": 3}

    first = await client.post("/api/v1/ask", json=q)
    second = await client.post("/api/v1/ask", json=q)

    assert first.status_code == second.status_code == 200
    assert first.json()["answer"] == second.json()["answer"]


async def test_delete_document(client: AsyncClient) -> None:
    document_id = await _ingest_markdown(client)

    deleted = await client.delete(f"/api/v1/documents/{document_id}")
    assert deleted.status_code == 204

    missing = await client.get(f"/api/v1/documents/{document_id}")
    assert missing.status_code == 404
    assert missing.json()["code"] == "document_not_found"


async def test_reindex_document(client: AsyncClient) -> None:
    document_id = await _ingest_markdown(client)
    response = await client.post(f"/api/v1/documents/{document_id}/reindex")
    assert response.status_code == 200
    assert response.json()["status"] == "indexed"


async def test_global_reindex(client: AsyncClient) -> None:
    await _ingest_markdown(client)
    response = await client.post("/api/v1/reindex")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


async def test_upload_docx(client: AsyncClient) -> None:
    document = docx.Document()
    document.add_paragraph("Uploaded report about Paris and France.")
    buffer = io.BytesIO()
    document.save(buffer)

    response = await client.post(
        "/api/v1/documents/upload",
        data={"source_type": "docx"},
        files={"file": ("report.docx", buffer.getvalue())},
    )
    assert response.status_code == 201, response.text
    assert response.json()["documents"][0]["source_type"] == "docx"


async def test_ingest_requires_uri_or_text(client: AsyncClient) -> None:
    response = await client.post("/api/v1/documents", json={"source_type": "web"})
    assert response.status_code == 422


async def test_bad_document_id_is_validation_error(client: AsyncClient) -> None:
    response = await client.get("/api/v1/documents/not-a-uuid")
    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"
