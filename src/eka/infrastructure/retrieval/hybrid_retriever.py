"""Hybrid retriever combining several retrievers via Reciprocal Rank Fusion."""

from __future__ import annotations

import asyncio
from collections.abc import Sequence

from eka.core.exceptions import ValidationError
from eka.domain.entities import Query, ScoredChunk
from eka.domain.ports import Retriever

DEFAULT_RRF_K = 60


class HybridRetriever(Retriever):
    """Fuses results from multiple retrievers using Reciprocal Rank Fusion (RRF).

    RRF combines rankings without relying on the raw score scales, which makes it
    well suited to mixing dense (cosine) and sparse (BM25) retrievers. Each item's
    fused score is ``sum(1 / (k + rank))`` across the retrievers that returned it.
    """

    def __init__(self, retrievers: Sequence[Retriever], *, rrf_k: int = DEFAULT_RRF_K) -> None:
        if not retrievers:
            raise ValidationError("HybridRetriever requires at least one retriever.")
        if rrf_k < 1:
            raise ValidationError("rrf_k must be a positive integer.")
        self._retrievers = list(retrievers)
        self._rrf_k = rrf_k

    async def retrieve(self, query: Query) -> list[ScoredChunk]:
        result_lists = await asyncio.gather(
            *(retriever.retrieve(query) for retriever in self._retrievers)
        )

        fused_scores: dict[str, float] = {}
        chunk_by_id: dict[str, ScoredChunk] = {}

        for results in result_lists:
            for rank, scored in enumerate(results):
                key = str(scored.chunk.id)
                fused_scores[key] = fused_scores.get(key, 0.0) + 1.0 / (self._rrf_k + rank + 1)
                chunk_by_id.setdefault(key, scored)

        ranked = sorted(fused_scores.items(), key=lambda item: item[1], reverse=True)
        return [
            ScoredChunk(chunk=chunk_by_id[key].chunk, score=score, method="hybrid")
            for key, score in ranked[: query.top_k]
        ]


__all__ = ["HybridRetriever"]
