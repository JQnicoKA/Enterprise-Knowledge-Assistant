"""Unit tests for ORM <-> domain mappers (no database involved)."""

from __future__ import annotations

import pytest

from eka.domain.value_objects import DocumentMetadata, DocumentStatus
from eka.infrastructure.database.mappers import (
    document_to_domain,
    document_to_model,
    metadata_from_dict,
    metadata_to_dict,
)
from tests.support.factories import make_chunk, make_document


@pytest.mark.unit
def test_metadata_roundtrip() -> None:
    metadata = DocumentMetadata(
        source="doc://x",
        title="Title",
        author="Alice",
        language="en",
        tags=("a", "b"),
        extra={"k": "v"},
    )
    restored = metadata_from_dict(metadata_to_dict(metadata))
    assert restored == metadata


@pytest.mark.unit
def test_document_roundtrip_preserves_state_and_chunks() -> None:
    doc = make_document(source="doc://round", content="full text")
    doc.add_chunk(make_chunk(document_id=doc.id, content="chunk one", index=0))
    doc.add_chunk(make_chunk(document_id=doc.id, content="chunk two", index=1))
    doc.mark_processing()
    doc.mark_indexed()

    restored = document_to_domain(document_to_model(doc))

    assert restored.id == doc.id
    assert restored.status == DocumentStatus.INDEXED
    assert restored.content == "full text"
    assert restored.metadata.source == "doc://round"
    assert restored.chunk_count == 2
    assert [c.content for c in restored.chunks] == ["chunk one", "chunk two"]
    assert restored.chunks[0].document_id == doc.id
