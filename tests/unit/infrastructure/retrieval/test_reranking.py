"""Unit tests for rerankers."""

from __future__ import annotations

import pytest

from eka.domain.entities import Query, ScoredChunk
from eka.infrastructure.retrieval import LexicalReranker
from tests.support.factories import make_chunk


@pytest.mark.unit
async def test_lexical_reranker_promotes_overlapping_chunk() -> None:
    relevant = ScoredChunk(make_chunk(content="the quick brown fox jumps"), score=0.1)
    irrelevant = ScoredChunk(make_chunk(content="completely unrelated content"), score=0.9)

    reranked = await LexicalReranker().rerank(
        Query(text="quick brown fox", top_k=2), [irrelevant, relevant]
    )

    assert reranked[0].chunk.id == relevant.chunk.id
    assert reranked[0].method == "rerank"
    assert reranked[0].score >= reranked[1].score


@pytest.mark.unit
async def test_lexical_reranker_empty_query_keeps_order() -> None:
    candidates = [ScoredChunk(make_chunk(content="a"), 0.5)]
    reranked = await LexicalReranker().rerank(Query(text="!!!", top_k=1), candidates)
    assert reranked == candidates


@pytest.mark.unit
async def test_lexical_reranker_handles_empty_candidates() -> None:
    assert await LexicalReranker().rerank(Query(text="anything", top_k=5), []) == []
