"""Rerankers: a dependency-free lexical reranker and a cross-encoder reranker."""

from __future__ import annotations

import asyncio
import math
from collections.abc import Sequence
from typing import Any

from eka.core.exceptions import ConfigurationError
from eka.domain.entities import Query, ScoredChunk
from eka.domain.ports import Reranker
from eka.infrastructure.retrieval.tokenization import tokenize

DEFAULT_CROSS_ENCODER = "cross-encoder/ms-marco-MiniLM-L-6-v2"


class LexicalReranker(Reranker):
    """Reranks candidates by token-overlap (cosine over token sets).

    A lightweight, offline default. It rewards candidates sharing more query
    terms; for production-grade relevance use :class:`CrossEncoderReranker`.
    """

    async def rerank(self, query: Query, candidates: Sequence[ScoredChunk]) -> list[ScoredChunk]:
        query_tokens = set(tokenize(query.text))
        if not query_tokens:
            return list(candidates)

        reranked = [
            ScoredChunk(
                chunk=candidate.chunk,
                score=self._overlap(query_tokens, candidate.chunk.content),
                method="rerank",
            )
            for candidate in candidates
        ]
        reranked.sort(key=lambda item: item.score, reverse=True)
        return reranked

    @staticmethod
    def _overlap(query_tokens: set[str], content: str) -> float:
        doc_tokens = set(tokenize(content))
        if not doc_tokens:
            return 0.0
        intersection = len(query_tokens & doc_tokens)
        return intersection / math.sqrt(len(query_tokens) * len(doc_tokens))


class CrossEncoderReranker(Reranker):
    """Reranks candidates with a Sentence-Transformers cross-encoder (``ml`` extra)."""

    def __init__(self, model_name: str = DEFAULT_CROSS_ENCODER) -> None:
        try:
            from sentence_transformers import CrossEncoder
        except ImportError as exc:  # pragma: no cover - exercised only without the extra
            raise ConfigurationError(
                "sentence-transformers is not installed. Install the 'ml' extra: "
                'pip install -e ".[ml]"'
            ) from exc
        self._model = CrossEncoder(model_name)

    async def rerank(self, query: Query, candidates: Sequence[ScoredChunk]) -> list[ScoredChunk]:
        items = list(candidates)
        if not items:
            return []
        scores = await asyncio.to_thread(self._predict, query.text, items)
        reranked = [
            ScoredChunk(chunk=item.chunk, score=float(score), method="rerank")
            for item, score in zip(items, scores, strict=True)
        ]
        reranked.sort(key=lambda item: item.score, reverse=True)
        return reranked

    def _predict(self, question: str, items: list[ScoredChunk]) -> Any:
        pairs = [(question, item.chunk.content) for item in items]
        return self._model.predict(pairs)


__all__ = ["CrossEncoderReranker", "LexicalReranker"]
