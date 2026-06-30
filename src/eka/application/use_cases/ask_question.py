"""Use case: answer a question with the RAG pipeline.

Pipeline: ``Query -> Retrieval -> (Rerank) -> Context building -> LLM -> Answer``.
The use case depends only on domain ports, so it is fully testable with fakes and
agnostic to the concrete vector store, reranker or LLM provider.
"""

from __future__ import annotations

import hashlib
import json
import time

from eka.application.dto import AskQuestionInput
from eka.application.prompts import NO_CONTEXT_ANSWER, RAG_SYSTEM_PROMPT, build_user_prompt
from eka.application.serialization import answer_from_dict, answer_to_dict
from eka.core.logging import get_logger
from eka.domain.entities import Answer, Query
from eka.domain.ports import LLM, Cache, Reranker, Retriever
from eka.domain.services import ContextBuilder, estimate_confidence, invalid_citation_markers

_logger = get_logger("eka.usecase.ask")

_CACHE_PREFIX = "eka:answer:"


class AskQuestionUseCase:
    """Orchestrates retrieval, reranking, context building and generation."""

    def __init__(
        self,
        *,
        retriever: Retriever,
        llm: LLM,
        reranker: Reranker | None = None,
        context_builder: ContextBuilder | None = None,
        cache: Cache | None = None,
        cache_ttl: int | None = 3600,
    ) -> None:
        self._retriever = retriever
        self._llm = llm
        self._reranker = reranker
        self._context_builder = context_builder or ContextBuilder()
        self._cache = cache
        self._cache_ttl = cache_ttl

    async def execute(self, request: AskQuestionInput) -> Answer:
        """Run the RAG pipeline and return a grounded, cited answer."""
        start = time.perf_counter()

        cached = await self._read_cache(request)
        if cached is not None:
            _logger.info("answer_cache_hit", question=request.question)
            return cached

        query = Query(
            text=request.question,
            top_k=request.top_k,
            rerank_top_k=request.rerank_top_k,
            filters=request.filters,
        )

        candidates = await self._retriever.retrieve(query)
        _logger.info("retrieved_candidates", count=len(candidates), top_k=query.top_k)

        if not candidates:
            return self._empty_answer(query, start)

        if self._reranker is not None:
            candidates = await self._reranker.rerank(query, candidates)
            _logger.info("reranked_candidates", count=len(candidates))

        selected = candidates[: query.final_k]
        context = self._context_builder.build(selected)

        if context.is_empty:
            return self._empty_answer(query, start)

        response = await self._llm.generate(
            system=RAG_SYSTEM_PROMPT,
            prompt=build_user_prompt(context=context.text, question=query.text),
        )

        hallucinated = invalid_citation_markers(response.text, len(context.citations))
        if hallucinated:
            _logger.warning(
                "invalid_citation_markers",
                markers=sorted(hallucinated),
                available=len(context.citations),
            )

        latency_ms = (time.perf_counter() - start) * 1000
        answer = Answer(
            question=query.text,
            text=response.text,
            citations=context.citations,
            confidence=estimate_confidence(selected),
            model=response.model,
            latency_ms=round(latency_ms, 2),
            usage=response.usage,
        )
        _logger.info(
            "answer_generated",
            citations=len(answer.citations),
            confidence=round(answer.confidence, 3),
            latency_ms=answer.latency_ms,
        )
        await self._write_cache(request, answer)
        return answer

    # -- Caching -----------------------------------------------------------
    @staticmethod
    def _cache_key(request: AskQuestionInput) -> str:
        payload = json.dumps(
            {
                "q": request.question,
                "top_k": request.top_k,
                "rerank_top_k": request.rerank_top_k,
                "filters": dict(sorted(request.filters.items())),
            },
            sort_keys=True,
        )
        digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        return f"{_CACHE_PREFIX}{digest}"

    async def _read_cache(self, request: AskQuestionInput) -> Answer | None:
        if self._cache is None:
            return None
        raw = await self._cache.get(self._cache_key(request))
        if raw is None:
            return None
        return answer_from_dict(json.loads(raw))

    async def _write_cache(self, request: AskQuestionInput, answer: Answer) -> None:
        if self._cache is None:
            return
        await self._cache.set(
            self._cache_key(request),
            json.dumps(answer_to_dict(answer)),
            ttl=self._cache_ttl,
        )

    def _empty_answer(self, query: Query, start: float) -> Answer:
        latency_ms = (time.perf_counter() - start) * 1000
        _logger.info("no_context_answer", question=query.text)
        return Answer(
            question=query.text,
            text=NO_CONTEXT_ANSWER,
            citations=[],
            confidence=0.0,
            model="none",
            latency_ms=round(latency_ms, 2),
            usage=None,
        )


__all__ = ["AskQuestionUseCase"]
