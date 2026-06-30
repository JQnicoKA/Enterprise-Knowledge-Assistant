"""Unit tests for Answer serialisation round-trips."""

from __future__ import annotations

import pytest

from eka.application.serialization import answer_from_dict, answer_to_dict
from eka.domain.entities import Answer
from eka.domain.value_objects import ChunkId, ChunkLocation, Citation, DocumentId, TokenUsage


def _answer() -> Answer:
    citation = Citation(
        marker=1,
        document_id=DocumentId.new(),
        chunk_id=ChunkId.new(),
        source="doc://a",
        snippet="Paris is the capital.",
        score=0.91,
        location=ChunkLocation(chunk_index=2, page=1, char_start=10, char_end=40),
    )
    return Answer(
        question="What is the capital of France?",
        text="Paris [1].",
        citations=[citation],
        confidence=0.8,
        model="gpt-4o-mini",
        latency_ms=123.4,
        usage=TokenUsage(prompt_tokens=10, completion_tokens=5, cost_usd=0.0001),
    )


@pytest.mark.unit
def test_answer_roundtrip_preserves_all_fields() -> None:
    original = _answer()
    restored = answer_from_dict(answer_to_dict(original))

    assert restored.question == original.question
    assert restored.text == original.text
    assert restored.confidence == original.confidence
    assert restored.model == original.model
    assert restored.latency_ms == original.latency_ms
    assert restored.usage == original.usage
    assert restored.created_at == original.created_at

    assert len(restored.citations) == 1
    rc, oc = restored.citations[0], original.citations[0]
    assert rc.marker == oc.marker
    assert rc.document_id == oc.document_id
    assert rc.chunk_id == oc.chunk_id
    assert rc.source == oc.source
    assert rc.location == oc.location


@pytest.mark.unit
def test_answer_roundtrip_without_usage_or_location() -> None:
    answer = Answer(
        question="q",
        text="I don't have enough information to answer that.",
        citations=[],
        confidence=0.0,
        model="none",
        latency_ms=1.0,
        usage=None,
    )
    restored = answer_from_dict(answer_to_dict(answer))
    assert restored.usage is None
    assert restored.citations == []
