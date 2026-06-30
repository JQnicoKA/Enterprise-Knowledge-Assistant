"""Conversion between ORM models and domain entities.

Keeping mapping in one place ensures the domain never imports SQLAlchemy and the
ORM never leaks into business logic.
"""

from __future__ import annotations

from typing import Any

from eka.domain.entities import Chunk, Document
from eka.domain.value_objects import (
    ChunkId,
    ChunkLocation,
    DocumentId,
    DocumentMetadata,
    DocumentStatus,
    SourceType,
)
from eka.infrastructure.database.models import ChunkModel, DocumentModel


def metadata_to_dict(metadata: DocumentMetadata) -> dict[str, Any]:
    """Serialise :class:`DocumentMetadata` to a JSON-safe dict."""
    return {
        "source": metadata.source,
        "title": metadata.title,
        "author": metadata.author,
        "language": metadata.language,
        "tags": list(metadata.tags),
        "extra": dict(metadata.extra),
    }


def metadata_from_dict(data: dict[str, Any]) -> DocumentMetadata:
    """Rebuild :class:`DocumentMetadata` from its serialised form."""
    return DocumentMetadata(
        source=data["source"],
        title=data.get("title"),
        author=data.get("author"),
        language=data.get("language"),
        tags=tuple(data.get("tags", [])),
        extra=dict(data.get("extra", {})),
    )


def chunk_to_model(chunk: Chunk) -> ChunkModel:
    """Build a :class:`ChunkModel` from a domain :class:`Chunk`."""
    return ChunkModel(
        id=chunk.id.value,
        document_id=chunk.document_id.value,
        content=chunk.content,
        chunk_index=chunk.location.chunk_index,
        page=chunk.location.page,
        char_start=chunk.location.char_start,
        char_end=chunk.location.char_end,
        meta=metadata_to_dict(chunk.metadata),
    )


def chunk_to_domain(model: ChunkModel) -> Chunk:
    """Build a domain :class:`Chunk` from a :class:`ChunkModel`."""
    return Chunk(
        id=ChunkId(model.id),
        document_id=DocumentId(model.document_id),
        content=model.content,
        location=ChunkLocation(
            chunk_index=model.chunk_index,
            page=model.page,
            char_start=model.char_start,
            char_end=model.char_end,
        ),
        metadata=metadata_from_dict(model.meta),
        embedding=None,
    )


def document_to_model(document: Document) -> DocumentModel:
    """Build a :class:`DocumentModel` (with its chunks) from a domain document."""
    model = DocumentModel(
        id=document.id.value,
        source_type=document.source_type.value,
        status=document.status.value,
        content=document.content,
        meta=metadata_to_dict(document.metadata),
        error=document.error,
        created_at=document.created_at,
        updated_at=document.updated_at,
    )
    model.chunks = [chunk_to_model(chunk) for chunk in document.chunks]
    return model


def apply_document(model: DocumentModel, document: Document) -> None:
    """Update an existing :class:`DocumentModel` in place from a domain document."""
    model.source_type = document.source_type.value
    model.status = document.status.value
    model.content = document.content
    model.meta = metadata_to_dict(document.metadata)
    model.error = document.error
    model.updated_at = document.updated_at
    # Replacing the collection lets cascade delete-orphan clean up removed chunks.
    model.chunks = [chunk_to_model(chunk) for chunk in document.chunks]


def document_to_domain(model: DocumentModel) -> Document:
    """Build a domain :class:`Document` (with its chunks) from a model."""
    return Document(
        id=DocumentId(model.id),
        source_type=SourceType(model.source_type),
        metadata=metadata_from_dict(model.meta),
        content=model.content,
        status=DocumentStatus(model.status),
        chunks=[chunk_to_domain(chunk) for chunk in model.chunks],
        error=model.error,
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


__all__ = [
    "apply_document",
    "chunk_to_domain",
    "chunk_to_model",
    "document_to_domain",
    "document_to_model",
    "metadata_from_dict",
    "metadata_to_dict",
]
