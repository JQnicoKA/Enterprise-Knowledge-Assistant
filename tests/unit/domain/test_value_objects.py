"""Unit tests for domain value objects."""

from __future__ import annotations

import pytest

from eka.core.exceptions import ValidationError
from eka.domain.value_objects import (
    ChunkId,
    Citation,
    DocumentId,
    DocumentMetadata,
    Embedding,
    TokenUsage,
    clamp01,
    logistic,
)


@pytest.mark.unit
def test_document_id_roundtrip() -> None:
    doc_id = DocumentId.new()
    assert DocumentId.from_string(str(doc_id)) == doc_id


@pytest.mark.unit
def test_invalid_id_raises() -> None:
    with pytest.raises(ValidationError):
        DocumentId.from_string("not-a-uuid")
    with pytest.raises(ValidationError):
        ChunkId.from_string("nope")


@pytest.mark.unit
def test_embedding_dimension_and_validation() -> None:
    assert Embedding((0.1, 0.2, 0.3)).dimension == 3
    with pytest.raises(ValidationError):
        Embedding(())


@pytest.mark.unit
def test_metadata_requires_source() -> None:
    with pytest.raises(ValidationError):
        DocumentMetadata(source="  ")


@pytest.mark.unit
def test_value_objects_are_immutable_and_equal_by_value() -> None:
    a = Embedding((1.0, 2.0))
    b = Embedding((1.0, 2.0))
    assert a == b
    with pytest.raises(AttributeError):
        a.vector = (3.0,)  # type: ignore[misc]


@pytest.mark.unit
def test_token_usage_total() -> None:
    usage = TokenUsage(prompt_tokens=10, completion_tokens=5)
    assert usage.total_tokens == 15
    with pytest.raises(ValidationError):
        TokenUsage(prompt_tokens=-1)


@pytest.mark.unit
def test_citation_marker_must_be_positive() -> None:
    with pytest.raises(ValidationError):
        Citation(
            marker=0,
            document_id=DocumentId.new(),
            chunk_id=ChunkId.new(),
            source="s",
            snippet="x",
            score=0.5,
        )


@pytest.mark.unit
def test_math_helpers() -> None:
    assert clamp01(2.0) == 1.0
    assert clamp01(-1.0) == 0.0
    assert logistic(0.0) == pytest.approx(0.5)
    assert 0.0 < logistic(-5.0) < logistic(5.0) < 1.0
