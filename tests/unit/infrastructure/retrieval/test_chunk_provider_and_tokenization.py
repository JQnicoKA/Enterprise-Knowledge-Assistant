"""Unit tests for RepositoryChunkProvider and metadata matching."""

from __future__ import annotations

import pytest

from eka.infrastructure.retrieval.chunk_provider import RepositoryChunkProvider
from eka.infrastructure.retrieval.tokenization import metadata_matches, tokenize
from tests.support.factories import make_chunk, make_document
from tests.support.fakes import InMemoryDocumentRepository


@pytest.mark.unit
async def test_repository_chunk_provider_pages_through_all_documents() -> None:
    repository = InMemoryDocumentRepository()
    for d in range(5):
        document = make_document(source=f"doc://{d}")
        document.add_chunk(make_chunk(document_id=document.id, content=f"chunk {d}", index=0))
        await repository.add(document)

    provider = RepositoryChunkProvider(repository, page_size=2)
    chunks = await provider.iter_chunks()

    assert len(chunks) == 5
    assert {c.content for c in chunks} == {f"chunk {d}" for d in range(5)}


@pytest.mark.unit
async def test_repository_chunk_provider_empty() -> None:
    provider = RepositoryChunkProvider(InMemoryDocumentRepository())
    assert await provider.iter_chunks() == []


@pytest.mark.unit
def test_tokenize_lowercases_and_splits() -> None:
    assert tokenize("Hello, World! 42") == ["hello", "world", "42"]


@pytest.mark.unit
def test_metadata_matches_fields_tags_and_extra() -> None:
    chunk = make_chunk(content="x", source="doc://a")
    # source is a recognised field.
    assert metadata_matches(chunk, {"source": "doc://a"})
    assert not metadata_matches(chunk, {"source": "doc://other"})
    # unknown keys fall through to extra (absent -> no match).
    assert not metadata_matches(chunk, {"team": "platform"})
    # tags membership.
    assert not metadata_matches(chunk, {"tags": "missing"})
