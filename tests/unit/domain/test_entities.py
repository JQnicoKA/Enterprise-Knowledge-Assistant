"""Unit tests for domain entities and their invariants."""

from __future__ import annotations

import pytest

from eka.domain.entities import Document, Query
from eka.domain.exceptions import EmptyContentError, InvalidStateTransitionError
from eka.domain.value_objects import DocumentId, DocumentStatus
from tests.support.factories import make_chunk, make_document


@pytest.mark.unit
def test_document_starts_pending() -> None:
    doc = make_document()
    assert doc.status == DocumentStatus.PENDING
    assert doc.chunk_count == 0
    assert doc.is_indexed is False


@pytest.mark.unit
def test_valid_lifecycle() -> None:
    doc = make_document()
    doc.mark_processing()
    assert doc.status == DocumentStatus.PROCESSING
    doc.mark_indexed()
    assert doc.is_indexed is True


@pytest.mark.unit
def test_invalid_transition_raises() -> None:
    doc = make_document()
    with pytest.raises(InvalidStateTransitionError):
        doc.mark_indexed()  # cannot go PENDING -> INDEXED directly


@pytest.mark.unit
def test_mark_failed_records_reason() -> None:
    doc = make_document()
    doc.mark_processing()
    doc.mark_failed("boom")
    assert doc.status == DocumentStatus.FAILED
    assert doc.error == "boom"


@pytest.mark.unit
def test_add_chunk_enforces_ownership() -> None:
    doc = make_document()
    chunk = make_chunk(document_id=doc.id, content="hello")
    doc.add_chunk(chunk)
    assert doc.chunk_count == 1

    foreign = make_chunk(document_id=DocumentId.new(), content="other")
    with pytest.raises(InvalidStateTransitionError):
        doc.add_chunk(foreign)


@pytest.mark.unit
def test_set_chunks_replaces() -> None:
    doc = make_document()
    doc.set_chunks([make_chunk(document_id=doc.id, content="a", index=0)])
    doc.set_chunks(
        [
            make_chunk(document_id=doc.id, content="b", index=0),
            make_chunk(document_id=doc.id, content="c", index=1),
        ]
    )
    assert doc.chunk_count == 2


@pytest.mark.unit
def test_empty_chunk_content_rejected() -> None:
    doc = make_document()
    with pytest.raises(EmptyContentError):
        make_chunk(document_id=doc.id, content="   ")


@pytest.mark.unit
def test_query_validation_and_final_k() -> None:
    assert Query(text="hi", top_k=10).final_k == 10
    assert Query(text="hi", top_k=10, rerank_top_k=3).final_k == 3
    with pytest.raises(EmptyContentError):
        Query(text="  ")
    with pytest.raises(EmptyContentError):
        Query(text="hi", top_k=0)


@pytest.mark.unit
def test_document_create_uses_fresh_ids() -> None:
    d1 = make_document()
    d2 = make_document()
    assert d1.id != d2.id
    assert isinstance(d1, Document)
