"""Unit tests for vector, BM25 and hybrid retrievers."""

from __future__ import annotations

import pytest

from eka.core.exceptions import ValidationError
from eka.domain.entities import Query, ScoredChunk
from eka.infrastructure.retrieval import BM25Retriever, HybridRetriever, VectorRetriever
from tests.support.factories import make_chunk
from tests.support.fakes import (
    FakeChunkProvider,
    FakeEmbedder,
    FakeRetriever,
    FakeVectorStore,
)


@pytest.mark.unit
async def test_vector_retriever_embeds_and_searches() -> None:
    store = FakeVectorStore()
    chunks = [make_chunk(content="alpha", index=0), make_chunk(content="beta", index=1)]
    await store.upsert(chunks)
    retriever = VectorRetriever(embedder=FakeEmbedder(), vector_store=store)

    results = await retriever.retrieve(Query(text="alpha", top_k=2))

    assert len(results) == 2
    assert all(isinstance(r, ScoredChunk) for r in results)


@pytest.mark.unit
async def test_bm25_retriever_builds_lazily_and_ranks() -> None:
    provider = FakeChunkProvider(
        [
            make_chunk(content="machine learning models and training", index=0),
            make_chunk(content="cooking recipes for dinner", index=1),
        ]
    )
    retriever = BM25Retriever(provider)

    results = await retriever.retrieve(Query(text="machine learning", top_k=2))

    assert results[0].method == "keyword"
    assert "machine learning" in results[0].chunk.content


@pytest.mark.unit
async def test_bm25_retriever_applies_metadata_filter() -> None:
    provider = FakeChunkProvider(
        [
            make_chunk(content="shared topic alpha", source="doc://a", index=0),
            make_chunk(content="shared topic beta", source="doc://b", index=1),
        ]
    )
    retriever = BM25Retriever(provider)

    results = await retriever.retrieve(
        Query(text="shared topic", top_k=10, filters={"source": "doc://b"})
    )

    assert {r.chunk.metadata.source for r in results} == {"doc://b"}


@pytest.mark.unit
async def test_hybrid_retriever_fuses_with_rrf() -> None:
    c1 = make_chunk(content="one", index=0)
    c2 = make_chunk(content="two", index=1)
    c3 = make_chunk(content="three", index=2)
    # c2 appears in both lists, so RRF should rank it first.
    a = FakeRetriever([ScoredChunk(c1, 0.9), ScoredChunk(c2, 0.5)])
    b = FakeRetriever([ScoredChunk(c2, 0.8), ScoredChunk(c3, 0.4)])

    hybrid = HybridRetriever([a, b])
    results = await hybrid.retrieve(Query(text="q", top_k=3))

    assert results[0].chunk.id == c2.id
    assert results[0].method == "hybrid"
    assert {r.chunk.id for r in results} == {c1.id, c2.id, c3.id}


@pytest.mark.unit
def test_hybrid_retriever_validates_inputs() -> None:
    with pytest.raises(ValidationError):
        HybridRetriever([])
    with pytest.raises(ValidationError):
        HybridRetriever([FakeRetriever([])], rrf_k=0)
