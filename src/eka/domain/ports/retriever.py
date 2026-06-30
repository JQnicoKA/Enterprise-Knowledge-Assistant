"""Port: candidate retrieval."""

from __future__ import annotations

from abc import ABC, abstractmethod

from eka.domain.entities import Query, ScoredChunk


class Retriever(ABC):
    """Retrieves candidate chunks for a query.

    Concrete implementations (vector, BM25, hybrid) are introduced in step 6.
    A retriever typically returns more candidates than the final answer needs so
    a reranker can refine the ordering.
    """

    @abstractmethod
    async def retrieve(self, query: Query) -> list[ScoredChunk]:
        """Return candidate chunks ranked by relevance to the query."""


__all__ = ["Retriever"]
