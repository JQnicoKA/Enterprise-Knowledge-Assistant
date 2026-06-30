"""Port: vector database for similarity search."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence

from eka.domain.entities import Chunk, ScoredChunk
from eka.domain.value_objects import DocumentId, Embedding


class VectorStore(ABC):
    """Persists embedded chunks and performs vector similarity search.

    The Qdrant-backed implementation is introduced in step 5.
    """

    @abstractmethod
    async def upsert(self, chunks: Sequence[Chunk]) -> None:
        """Insert or update embedded chunks. Chunks must carry an embedding."""

    @abstractmethod
    async def search(
        self,
        embedding: Embedding,
        *,
        top_k: int,
        filters: Mapping[str, str] | None = None,
    ) -> list[ScoredChunk]:
        """Return the ``top_k`` most similar chunks, optionally filtered."""

    @abstractmethod
    async def delete_by_document(self, document_id: DocumentId) -> None:
        """Remove every chunk belonging to the given document."""


__all__ = ["VectorStore"]
