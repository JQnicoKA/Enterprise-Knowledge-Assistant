"""Unit tests for the IndexDocumentUseCase (fakes only)."""

from __future__ import annotations

import pytest

from eka.application.use_cases import IndexDocumentUseCase
from eka.domain.value_objects import DocumentStatus
from tests.support.factories import make_chunk, make_document
from tests.support.fakes import FakeEmbedder, FakeVectorStore, InMemoryDocumentRepository


class _ExplodingVectorStore(FakeVectorStore):
    async def upsert(self, chunks):  # type: ignore[override]
        raise RuntimeError("qdrant down")


def _document_with_chunks():
    doc = make_document()
    doc.add_chunk(make_chunk(document_id=doc.id, content="chunk a", index=0))
    doc.add_chunk(make_chunk(document_id=doc.id, content="chunk b", index=1))
    return doc


@pytest.mark.unit
async def test_indexing_embeds_upserts_and_marks_indexed() -> None:
    repo = InMemoryDocumentRepository()
    store = FakeVectorStore()
    doc = _document_with_chunks()
    await repo.add(doc)

    use_case = IndexDocumentUseCase(embedder=FakeEmbedder(), vector_store=store, repository=repo)
    result = await use_case.execute(doc.id)

    assert result.status == DocumentStatus.INDEXED
    assert len(store.chunks) == 2
    # Chunks were embedded before indexing.
    stored = await repo.get(doc.id)
    assert all(chunk.is_embedded for chunk in stored.chunks)


@pytest.mark.unit
async def test_failure_marks_document_failed_and_reraises() -> None:
    repo = InMemoryDocumentRepository()
    doc = _document_with_chunks()
    await repo.add(doc)

    use_case = IndexDocumentUseCase(
        embedder=FakeEmbedder(), vector_store=_ExplodingVectorStore(), repository=repo
    )

    with pytest.raises(RuntimeError, match="qdrant down"):
        await use_case.execute(doc.id)

    failed = await repo.get(doc.id)
    assert failed.status == DocumentStatus.FAILED
    assert failed.error == "qdrant down"


@pytest.mark.unit
async def test_reindex_indexed_document() -> None:
    repo = InMemoryDocumentRepository()
    store = FakeVectorStore()
    doc = _document_with_chunks()
    await repo.add(doc)
    use_case = IndexDocumentUseCase(embedder=FakeEmbedder(), vector_store=store, repository=repo)

    await use_case.execute(doc.id)
    # Re-indexing an already-indexed document must be allowed.
    result = await use_case.execute(doc.id)
    assert result.status == DocumentStatus.INDEXED
