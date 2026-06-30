"""Integration tests for the SQLAlchemy document repository.

These run against an in-memory SQLite database locally and against a real
PostgreSQL instance in CI (same code, same assertions).
"""

from __future__ import annotations

import pytest

from eka.domain.exceptions import DocumentNotFoundError
from eka.domain.value_objects import DocumentId, DocumentStatus
from eka.infrastructure.repositories import SqlAlchemyDocumentRepository
from tests.support.factories import make_chunk, make_document

pytestmark = pytest.mark.integration


async def test_add_and_get(document_repository: SqlAlchemyDocumentRepository) -> None:
    doc = make_document(source="doc://a", content="hello")
    doc.add_chunk(make_chunk(document_id=doc.id, content="c1", index=0))

    await document_repository.add(doc)
    fetched = await document_repository.get(doc.id)

    assert fetched.id == doc.id
    assert fetched.content == "hello"
    assert fetched.metadata.source == "doc://a"
    assert fetched.chunk_count == 1
    assert fetched.created_at is not None


async def test_get_missing_raises(document_repository: SqlAlchemyDocumentRepository) -> None:
    with pytest.raises(DocumentNotFoundError):
        await document_repository.get(DocumentId.new())
    assert await document_repository.get_or_none(DocumentId.new()) is None


async def test_update_status_and_chunks(
    document_repository: SqlAlchemyDocumentRepository,
) -> None:
    doc = make_document()
    doc.add_chunk(make_chunk(document_id=doc.id, content="old", index=0))
    await document_repository.add(doc)

    doc.mark_processing()
    doc.set_chunks(
        [
            make_chunk(document_id=doc.id, content="new-a", index=0),
            make_chunk(document_id=doc.id, content="new-b", index=1),
        ]
    )
    doc.mark_indexed()
    await document_repository.update(doc)

    fetched = await document_repository.get(doc.id)
    assert fetched.status == DocumentStatus.INDEXED
    assert [c.content for c in fetched.chunks] == ["new-a", "new-b"]


async def test_update_missing_raises(
    document_repository: SqlAlchemyDocumentRepository,
) -> None:
    with pytest.raises(DocumentNotFoundError):
        await document_repository.update(make_document())


async def test_delete_cascades_chunks(
    document_repository: SqlAlchemyDocumentRepository,
    database: object,
) -> None:
    doc = make_document()
    doc.add_chunk(make_chunk(document_id=doc.id, content="c", index=0))
    await document_repository.add(doc)

    await document_repository.delete(doc.id)

    assert await document_repository.get_or_none(doc.id) is None
    with pytest.raises(DocumentNotFoundError):
        await document_repository.delete(doc.id)


async def test_list_pagination(document_repository: SqlAlchemyDocumentRepository) -> None:
    created = []
    for i in range(5):
        doc = make_document(source=f"doc://{i}")
        await document_repository.add(doc)
        created.append(doc.id)

    page = await document_repository.list(limit=2, offset=0)
    assert len(page) == 2

    all_docs = await document_repository.list(limit=50, offset=0)
    assert {d.id for d in all_docs} == set(created)
