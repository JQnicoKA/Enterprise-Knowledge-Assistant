"""Domain entities.

Entities have identity and a lifecycle. ``Document`` is the aggregate root: it
owns its chunks and enforces lifecycle invariants. ``Chunk``, ``Query``,
``ScoredChunk`` and ``Answer`` complete the RAG model. The module is
framework-free (standard library only).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime

from eka.domain.exceptions import EmptyContentError, InvalidStateTransitionError
from eka.domain.value_objects import (
    ChunkId,
    ChunkLocation,
    Citation,
    DocumentId,
    DocumentMetadata,
    DocumentStatus,
    Embedding,
    SourceType,
    TokenUsage,
)

# Allowed lifecycle transitions for a document.
_ALLOWED_TRANSITIONS: dict[DocumentStatus, frozenset[DocumentStatus]] = {
    DocumentStatus.PENDING: frozenset({DocumentStatus.PROCESSING, DocumentStatus.FAILED}),
    DocumentStatus.PROCESSING: frozenset({DocumentStatus.INDEXED, DocumentStatus.FAILED}),
    DocumentStatus.INDEXED: frozenset({DocumentStatus.PROCESSING}),
    DocumentStatus.FAILED: frozenset({DocumentStatus.PROCESSING}),
}


def _utcnow() -> datetime:
    return datetime.now(UTC)


@dataclass(slots=True)
class Chunk:
    """A retrievable fragment of a document, optionally embedded."""

    id: ChunkId
    document_id: DocumentId
    content: str
    location: ChunkLocation
    metadata: DocumentMetadata
    embedding: Embedding | None = None

    def __post_init__(self) -> None:
        if not self.content or not self.content.strip():
            raise EmptyContentError("Chunk content must not be empty.")

    @classmethod
    def create(
        cls,
        *,
        document_id: DocumentId,
        content: str,
        location: ChunkLocation,
        metadata: DocumentMetadata,
        embedding: Embedding | None = None,
    ) -> Chunk:
        """Create a chunk with a fresh id."""
        return cls(
            id=ChunkId.new(),
            document_id=document_id,
            content=content,
            location=location,
            metadata=metadata,
            embedding=embedding,
        )

    def attach_embedding(self, embedding: Embedding) -> None:
        """Attach (or replace) the embedding for this chunk."""
        self.embedding = embedding

    @property
    def is_embedded(self) -> bool:
        """Whether an embedding has been computed for this chunk."""
        return self.embedding is not None


@dataclass(slots=True)
class Document:
    """Aggregate root representing an ingested knowledge source."""

    id: DocumentId
    source_type: SourceType
    metadata: DocumentMetadata
    content: str = ""
    status: DocumentStatus = DocumentStatus.PENDING
    chunks: list[Chunk] = field(default_factory=list)
    error: str | None = None
    created_at: datetime = field(default_factory=_utcnow)
    updated_at: datetime = field(default_factory=_utcnow)

    @classmethod
    def create(
        cls,
        *,
        source_type: SourceType,
        metadata: DocumentMetadata,
        content: str = "",
    ) -> Document:
        """Create a new document in the ``PENDING`` state with a fresh id."""
        return cls(id=DocumentId.new(), source_type=source_type, metadata=metadata, content=content)

    # -- Lifecycle ---------------------------------------------------------
    def _transition_to(self, target: DocumentStatus) -> None:
        if target not in _ALLOWED_TRANSITIONS[self.status]:
            raise InvalidStateTransitionError(
                f"Cannot transition document from {self.status} to {target}.",
                details={"from": str(self.status), "to": str(target)},
            )
        self.status = target
        self.updated_at = _utcnow()

    def mark_processing(self) -> None:
        """Move the document into the processing state."""
        self._transition_to(DocumentStatus.PROCESSING)
        self.error = None

    def mark_indexed(self) -> None:
        """Mark the document as successfully indexed."""
        self._transition_to(DocumentStatus.INDEXED)
        self.error = None

    def mark_failed(self, reason: str) -> None:
        """Mark the document as failed, recording the reason."""
        self._transition_to(DocumentStatus.FAILED)
        self.error = reason

    # -- Chunk management --------------------------------------------------
    def add_chunk(self, chunk: Chunk) -> None:
        """Attach a chunk, enforcing it belongs to this document."""
        if chunk.document_id != self.id:
            raise InvalidStateTransitionError(
                "Chunk does not belong to this document.",
                details={"document_id": str(self.id), "chunk_document_id": str(chunk.document_id)},
            )
        self.chunks.append(chunk)
        self.updated_at = _utcnow()

    def set_chunks(self, chunks: Sequence[Chunk]) -> None:
        """Replace the document's chunks in one operation."""
        self.chunks = []
        for chunk in chunks:
            self.add_chunk(chunk)

    @property
    def is_indexed(self) -> bool:
        """Whether the document is in the indexed state."""
        return self.status == DocumentStatus.INDEXED

    @property
    def chunk_count(self) -> int:
        """Number of chunks currently attached."""
        return len(self.chunks)


@dataclass(frozen=True, slots=True)
class Query:
    """A user question together with retrieval parameters."""

    text: str
    top_k: int = 5
    rerank_top_k: int | None = None
    filters: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.text or not self.text.strip():
            raise EmptyContentError("Query text must not be empty.")
        if self.top_k < 1:
            raise EmptyContentError("top_k must be a positive integer.")
        if self.rerank_top_k is not None and self.rerank_top_k < 1:
            raise EmptyContentError("rerank_top_k must be a positive integer when provided.")

    @property
    def final_k(self) -> int:
        """Number of chunks to keep after reranking."""
        return self.rerank_top_k or self.top_k


@dataclass(frozen=True, slots=True)
class ScoredChunk:
    """A chunk paired with a relevance score from retrieval or reranking."""

    chunk: Chunk
    score: float
    method: str | None = None


@dataclass(slots=True)
class Answer:
    """The final, grounded response produced by the RAG pipeline."""

    question: str
    text: str
    citations: list[Citation]
    confidence: float
    model: str
    latency_ms: float
    usage: TokenUsage | None = None
    created_at: datetime = field(default_factory=_utcnow)

    @property
    def has_citations(self) -> bool:
        """Whether the answer is backed by at least one citation."""
        return len(self.citations) > 0


__all__ = [
    "Answer",
    "Chunk",
    "Document",
    "Query",
    "ScoredChunk",
]
