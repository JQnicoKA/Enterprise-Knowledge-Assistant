"""Domain value objects.

Value objects are immutable (``frozen=True``) and compared by value. They carry
no identity and validate their own invariants on construction. The whole module
is framework-free (standard library only) to keep the domain core pure.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from uuid import UUID, uuid4

from eka.core.exceptions import ValidationError


class SourceType(StrEnum):
    """Origin format of an ingested document."""

    PDF = "pdf"
    DOCX = "docx"
    MARKDOWN = "markdown"
    GITHUB = "github"
    WEB = "web"
    TEXT = "text"


class DocumentStatus(StrEnum):
    """Lifecycle state of a document in the ingestion pipeline."""

    PENDING = "pending"
    PROCESSING = "processing"
    INDEXED = "indexed"
    FAILED = "failed"


class RetrievalMethod(StrEnum):
    """How a chunk was retrieved (used for observability and debugging)."""

    VECTOR = "vector"
    KEYWORD = "keyword"
    HYBRID = "hybrid"
    RERANK = "rerank"


@dataclass(frozen=True, slots=True)
class DocumentId:
    """Stable identifier for a :class:`~eka.domain.entities.Document`."""

    value: UUID

    @classmethod
    def new(cls) -> DocumentId:
        """Generate a fresh random id."""
        return cls(uuid4())

    @classmethod
    def from_string(cls, raw: str) -> DocumentId:
        """Parse an id from its string form, raising on malformed input."""
        try:
            return cls(UUID(raw))
        except (ValueError, AttributeError, TypeError) as exc:
            raise ValidationError(f"Invalid document id: {raw!r}") from exc

    def __str__(self) -> str:
        return str(self.value)


@dataclass(frozen=True, slots=True)
class ChunkId:
    """Stable identifier for a :class:`~eka.domain.entities.Chunk`."""

    value: UUID

    @classmethod
    def new(cls) -> ChunkId:
        """Generate a fresh random id."""
        return cls(uuid4())

    @classmethod
    def from_string(cls, raw: str) -> ChunkId:
        """Parse an id from its string form, raising on malformed input."""
        try:
            return cls(UUID(raw))
        except (ValueError, AttributeError, TypeError) as exc:
            raise ValidationError(f"Invalid chunk id: {raw!r}") from exc

    def __str__(self) -> str:
        return str(self.value)


@dataclass(frozen=True, slots=True)
class Embedding:
    """A dense vector representation of a piece of text."""

    vector: tuple[float, ...]

    def __post_init__(self) -> None:
        if not self.vector:
            raise ValidationError("Embedding vector must not be empty.")

    @property
    def dimension(self) -> int:
        """Number of components in the vector."""
        return len(self.vector)


@dataclass(frozen=True, slots=True)
class ChunkLocation:
    """Where a chunk sits within its source document."""

    chunk_index: int
    page: int | None = None
    char_start: int | None = None
    char_end: int | None = None

    def __post_init__(self) -> None:
        if self.chunk_index < 0:
            raise ValidationError("chunk_index must be non-negative.")


@dataclass(frozen=True, slots=True)
class DocumentMetadata:
    """Descriptive metadata attached to a document and its chunks."""

    source: str
    title: str | None = None
    author: str | None = None
    language: str | None = None
    tags: tuple[str, ...] = ()
    extra: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.source or not self.source.strip():
            raise ValidationError("Document metadata requires a non-empty source.")


@dataclass(frozen=True, slots=True)
class TokenUsage:
    """Token accounting (and optional cost) for a single LLM call."""

    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_usd: float | None = None

    def __post_init__(self) -> None:
        if self.prompt_tokens < 0 or self.completion_tokens < 0:
            raise ValidationError("Token counts must be non-negative.")

    @property
    def total_tokens(self) -> int:
        """Total tokens consumed by the call."""
        return self.prompt_tokens + self.completion_tokens


@dataclass(frozen=True, slots=True)
class Citation:
    """A reference to the chunk that supports part of an answer.

    ``marker`` is the bracketed index (``[1]``, ``[2]`` ...) shown inline in the
    generated answer, letting the UI map a citation to its source.
    """

    marker: int
    document_id: DocumentId
    chunk_id: ChunkId
    source: str
    snippet: str
    score: float
    location: ChunkLocation | None = None

    def __post_init__(self) -> None:
        if self.marker < 1:
            raise ValidationError("Citation marker must be a positive integer.")


def clamp01(value: float) -> float:
    """Clamp a float into the ``[0, 1]`` range."""
    return max(0.0, min(1.0, value))


def logistic(value: float) -> float:
    """Squash any real number into ``(0, 1)`` via the logistic function.

    Useful to normalise unbounded scores (e.g. cross-encoder logits) into a
    probability-like confidence value.
    """
    return 1.0 / (1.0 + math.exp(-value))


__all__ = [
    "ChunkId",
    "ChunkLocation",
    "Citation",
    "DocumentId",
    "DocumentMetadata",
    "DocumentStatus",
    "Embedding",
    "RetrievalMethod",
    "SourceType",
    "TokenUsage",
    "clamp01",
    "logistic",
]
