"""Port: candidate reranking."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence

from eka.domain.entities import Query, ScoredChunk


class Reranker(ABC):
    """Re-orders retrieved candidates by relevance to the query.

    A cross-encoder implementation is introduced in step 6.
    """

    @abstractmethod
    async def rerank(self, query: Query, candidates: Sequence[ScoredChunk]) -> list[ScoredChunk]:
        """Return the candidates re-scored and sorted by descending relevance."""


__all__ = ["Reranker"]
