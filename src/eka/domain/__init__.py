"""Domain layer: enterprise business rules.

This package is intentionally free of any framework dependency. It exposes the
entities, value objects, ports and services that make up the RAG core.
"""

from __future__ import annotations

from eka.domain.entities import Answer, Chunk, Document, Query, ScoredChunk
from eka.domain.services import BuiltContext, ContextBuilder, estimate_confidence
from eka.domain.value_objects import (
    ChunkId,
    ChunkLocation,
    Citation,
    DocumentId,
    DocumentMetadata,
    DocumentStatus,
    Embedding,
    RetrievalMethod,
    SourceType,
    TokenUsage,
)

__all__ = [
    "Answer",
    "BuiltContext",
    "Chunk",
    "ChunkId",
    "ChunkLocation",
    "Citation",
    "ContextBuilder",
    "Document",
    "DocumentId",
    "DocumentMetadata",
    "DocumentStatus",
    "Embedding",
    "Query",
    "RetrievalMethod",
    "ScoredChunk",
    "SourceType",
    "TokenUsage",
    "estimate_confidence",
]
