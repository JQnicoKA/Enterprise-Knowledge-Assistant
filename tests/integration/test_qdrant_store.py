"""Integration tests for the Qdrant vector store (in-memory, offline)."""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest
import pytest_asyncio

from eka.core.exceptions import ValidationError
from eka.domain.value_objects import DocumentId
from eka.infrastructure.embeddings import HashingEmbedder
from eka.infrastructure.vector_store import QdrantVectorStore
from tests.support.factories import make_chunk

pytestmark = pytest.mark.integration

_DIM = 64


@pytest_asyncio.fixture
async def store() -> AsyncIterator[QdrantVectorStore]:
    vector_store = QdrantVectorStore.in_memory(collection="test", vector_size=_DIM)
    yield vector_store
    await vector_store.close()


async def _embed_chunk(embedder: HashingEmbedder, **kwargs: object):
    chunk = make_chunk(**kwargs)  # type: ignore[arg-type]
    chunk.attach_embedding(await embedder.embed_query(chunk.content))
    return chunk


async def test_upsert_and_search_returns_relevant_chunk(store: QdrantVectorStore) -> None:
    embedder = HashingEmbedder(dimension=_DIM)
    doc_id = DocumentId.new()
    chunks = [
        await _embed_chunk(
            embedder, document_id=doc_id, content="Paris is the capital of France", index=0
        ),
        await _embed_chunk(
            embedder, document_id=doc_id, content="bananas are yellow fruit", index=1
        ),
    ]
    await store.upsert(chunks)

    query = await embedder.embed_query("What is the capital of France?")
    results = await store.search(query, top_k=2)

    assert len(results) == 2
    assert "Paris" in results[0].chunk.content
    assert results[0].score >= results[1].score
    assert results[0].method == "vector"


async def test_metadata_roundtrips_through_payload(store: QdrantVectorStore) -> None:
    embedder = HashingEmbedder(dimension=_DIM)
    chunk = await _embed_chunk(embedder, content="hello", source="doc://payload", index=3)
    await store.upsert([chunk])

    [result] = await store.search(await embedder.embed_query("hello"), top_k=1)
    assert result.chunk.id == chunk.id
    assert result.chunk.document_id == chunk.document_id
    assert result.chunk.metadata.source == "doc://payload"
    assert result.chunk.location.chunk_index == 3


async def test_filter_restricts_results(store: QdrantVectorStore) -> None:
    embedder = HashingEmbedder(dimension=_DIM)
    a = await _embed_chunk(embedder, content="alpha content", source="doc://a")
    b = await _embed_chunk(embedder, content="beta content", source="doc://b")
    await store.upsert([a, b])

    results = await store.search(
        await embedder.embed_query("content"), top_k=10, filters={"source": "doc://b"}
    )
    assert {r.chunk.metadata.source for r in results} == {"doc://b"}


async def test_delete_by_document(store: QdrantVectorStore) -> None:
    embedder = HashingEmbedder(dimension=_DIM)
    doc_id = DocumentId.new()
    chunk = await _embed_chunk(embedder, document_id=doc_id, content="to be deleted")
    await store.upsert([chunk])

    await store.delete_by_document(doc_id)

    results = await store.search(await embedder.embed_query("to be deleted"), top_k=5)
    assert all(r.chunk.document_id != doc_id for r in results)


async def test_upsert_rejects_dimension_mismatch(store: QdrantVectorStore) -> None:
    wrong = HashingEmbedder(dimension=8)
    chunk = make_chunk(content="x")
    chunk.attach_embedding(await wrong.embed_query("x"))
    with pytest.raises(ValidationError):
        await store.upsert([chunk])


async def test_upsert_empty_is_noop(store: QdrantVectorStore) -> None:
    await store.upsert([])  # should not raise


async def test_upsert_requires_embedding(store: QdrantVectorStore) -> None:
    with pytest.raises(ValidationError):
        await store.upsert([make_chunk(content="no embedding")])
