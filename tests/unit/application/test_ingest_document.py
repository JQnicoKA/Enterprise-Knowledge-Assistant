"""Unit tests for the IngestDocumentUseCase (loaders + chunker + in-memory repo)."""

from __future__ import annotations

import pytest

from eka.application.use_cases import IngestDocumentUseCase
from eka.core.exceptions import ValidationError
from eka.domain.ingestion.chunking import RecursiveCharacterChunker
from eka.domain.ingestion.models import LoadRequest
from eka.domain.value_objects import DocumentStatus, SourceType
from eka.infrastructure.loaders import LoaderRegistry
from tests.support.fakes import InMemoryDocumentRepository


def _use_case(repository: InMemoryDocumentRepository) -> IngestDocumentUseCase:
    return IngestDocumentUseCase(
        loader=LoaderRegistry.default(),
        chunker=RecursiveCharacterChunker(chunk_size=40, chunk_overlap=5),
        repository=repository,
    )


@pytest.mark.unit
async def test_ingest_markdown_persists_chunked_document() -> None:
    repository = InMemoryDocumentRepository()
    use_case = _use_case(repository)
    body = "# Title\n\n" + ("Sentence number one. Sentence number two. " * 5)

    [document] = await use_case.execute(
        LoadRequest(source_type=SourceType.MARKDOWN, data=body.encode(), filename="doc.md")
    )

    assert document.status == DocumentStatus.PENDING
    assert document.chunk_count > 1
    assert document.metadata.title == "Title"
    # Document was persisted and is retrievable.
    stored = await repository.get(document.id)
    assert stored.chunk_count == document.chunk_count
    # Every chunk belongs to the document and is non-empty.
    assert all(c.document_id == document.id and c.content for c in stored.chunks)


@pytest.mark.unit
async def test_ingest_rejects_empty_content() -> None:
    repository = InMemoryDocumentRepository()
    use_case = _use_case(repository)
    with pytest.raises(ValidationError):
        await use_case.execute(
            LoadRequest(source_type=SourceType.TEXT, data=b"   \n  ", filename="empty.txt")
        )


@pytest.mark.unit
async def test_ingest_chunk_offsets_map_back_to_content() -> None:
    repository = InMemoryDocumentRepository()
    use_case = _use_case(repository)
    body = "Alpha beta gamma. " * 10

    [document] = await use_case.execute(
        LoadRequest(source_type=SourceType.TEXT, data=body.encode(), filename="t.txt")
    )

    for chunk in document.chunks:
        loc = chunk.location
        assert loc.char_start is not None and loc.char_end is not None
        assert document.content[loc.char_start : loc.char_end] == chunk.content
