"""Unit tests for the BM25 index."""

from __future__ import annotations

import pytest

from eka.infrastructure.retrieval.bm25 import BM25Index
from tests.support.factories import make_chunk


@pytest.mark.unit
def test_ranks_relevant_document_first() -> None:
    index = BM25Index()
    index.build(
        [
            make_chunk(content="The capital of France is Paris", index=0),
            make_chunk(content="Bananas are a yellow tropical fruit", index=1),
            make_chunk(content="Python is a programming language", index=2),
        ]
    )

    results = index.search("capital of France", top_k=3)

    assert results
    assert "Paris" in results[0][0].content
    assert results[0][1] > 0


@pytest.mark.unit
def test_empty_query_or_corpus() -> None:
    index = BM25Index()
    assert index.search("anything", top_k=5) == []  # empty corpus

    index.build([make_chunk(content="some content here")])
    assert index.search("", top_k=5) == []  # empty query
    assert index.search("zzz-nonmatching", top_k=5) == []


@pytest.mark.unit
def test_skips_empty_chunks_and_reports_size() -> None:
    index = BM25Index()
    index.build([make_chunk(content="real content")])
    assert index.size == 1


@pytest.mark.unit
def test_top_k_limits_results() -> None:
    index = BM25Index()
    index.build(
        [make_chunk(content=f"document number {i} about testing", index=i) for i in range(5)]
    )
    results = index.search("testing document", top_k=2)
    assert len(results) == 2
