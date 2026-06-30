"""Value objects for the ingestion pipeline."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

from eka.core.exceptions import ValidationError
from eka.domain.value_objects import DocumentMetadata, SourceType


@dataclass(frozen=True, slots=True)
class LoadRequest:
    """A request to ingest content from a source.

    File-based sources (PDF/DOCX/Markdown) provide ``data`` (and optionally
    ``filename``); URI-based sources (Web/GitHub) provide ``uri``. ``extra``
    carries user-supplied metadata to attach to the produced documents.
    """

    source_type: SourceType
    uri: str | None = None
    data: bytes | None = None
    filename: str | None = None
    extra: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.uri is None and self.data is None:
            raise ValidationError("A LoadRequest requires either 'uri' or 'data'.")


@dataclass(frozen=True, slots=True)
class RawDocument:
    """Text extracted from a source, before cleaning and chunking."""

    content: str
    source_type: SourceType
    metadata: DocumentMetadata


@dataclass(frozen=True, slots=True)
class ChunkPiece:
    """A contiguous slice of cleaned text with its character offsets."""

    index: int
    text: str
    char_start: int
    char_end: int


__all__ = ["ChunkPiece", "LoadRequest", "RawDocument"]
