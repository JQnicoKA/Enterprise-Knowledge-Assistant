"""Factory helpers to build domain objects in tests with minimal boilerplate."""

from __future__ import annotations

from eka.domain.entities import Chunk, Document, ScoredChunk
from eka.domain.value_objects import (
    ChunkLocation,
    DocumentId,
    DocumentMetadata,
    Embedding,
    SourceType,
)


def make_metadata(source: str = "test://doc", **kwargs: object) -> DocumentMetadata:
    return DocumentMetadata(source=source, **kwargs)  # type: ignore[arg-type]


def make_document(*, source: str = "test://doc", content: str = "body") -> Document:
    return Document.create(
        source_type=SourceType.TEXT,
        metadata=make_metadata(source),
        content=content,
    )


def make_chunk(
    *,
    document_id: DocumentId | None = None,
    content: str = "chunk content",
    index: int = 0,
    source: str = "test://doc",
    embedded: bool = False,
) -> Chunk:
    doc_id = document_id or DocumentId.new()
    return Chunk.create(
        document_id=doc_id,
        content=content,
        location=ChunkLocation(chunk_index=index),
        metadata=make_metadata(source),
        embedding=Embedding((0.1, 0.2, 0.3)) if embedded else None,
    )


def make_scored_chunk(
    *, content: str = "chunk content", score: float = 0.9, source: str = "test://doc"
) -> ScoredChunk:
    return ScoredChunk(chunk=make_chunk(content=content, source=source), score=score)


__all__ = ["make_chunk", "make_document", "make_metadata", "make_scored_chunk"]
