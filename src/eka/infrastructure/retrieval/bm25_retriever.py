"""Lexical (BM25) retriever backed by an in-memory index."""

from __future__ import annotations

from eka.core.logging import get_logger
from eka.domain.entities import Query, ScoredChunk
from eka.domain.ports import ChunkProvider, Retriever
from eka.infrastructure.retrieval.bm25 import BM25Index
from eka.infrastructure.retrieval.tokenization import metadata_matches

_logger = get_logger("eka.retrieval.bm25")

# Over-fetch factor so metadata filtering does not starve the result set.
_FILTER_FETCH_FACTOR = 5


class BM25Retriever(Retriever):
    """Retrieves chunks lexically, building its index lazily from a provider."""

    def __init__(self, provider: ChunkProvider, *, k1: float = 1.5, b: float = 0.75) -> None:
        self._provider = provider
        self._index = BM25Index(k1=k1, b=b)
        self._built = False

    async def refresh(self) -> None:
        """Rebuild the index from the current corpus."""
        chunks = await self._provider.iter_chunks()
        self._index.build(chunks)
        self._built = True
        _logger.info("bm25_index_built", documents=self._index.size)

    async def retrieve(self, query: Query) -> list[ScoredChunk]:
        if not self._built:
            await self.refresh()

        fetch = query.top_k * _FILTER_FETCH_FACTOR if query.filters else query.top_k
        results = self._index.search(query.text, fetch)

        scored = [
            ScoredChunk(chunk=chunk, score=score, method="keyword")
            for chunk, score in results
            if not query.filters or metadata_matches(chunk, query.filters)
        ]
        return scored[: query.top_k]


__all__ = ["BM25Retriever"]
