"""Instrumentation wrappers that record metrics around domain ports.

Each wrapper implements the same port it decorates, so they slot in at the
composition root without the domain or application layers ever importing
Prometheus. This keeps the metrics concern at the infrastructure boundary.
"""

from __future__ import annotations

import time
from collections.abc import Mapping, Sequence

from eka.domain.entities import Chunk, Query, ScoredChunk
from eka.domain.ports import LLM, Embedder, LLMResponse, Retriever, VectorStore
from eka.domain.value_objects import DocumentId, Embedding
from eka.observability import metrics


class MeteredEmbedder(Embedder):
    """Times embedding calls."""

    def __init__(self, inner: Embedder) -> None:
        self._inner = inner

    @property
    def dimension(self) -> int:
        return self._inner.dimension

    async def embed_documents(self, texts: Sequence[str]) -> list[Embedding]:
        with metrics.EMBEDDING_LATENCY.labels(operation="documents").time():
            return await self._inner.embed_documents(texts)

    async def embed_query(self, text: str) -> Embedding:
        with metrics.EMBEDDING_LATENCY.labels(operation="query").time():
            return await self._inner.embed_query(text)


class MeteredVectorStore(VectorStore):
    """Times vector searches; delegates everything else."""

    def __init__(self, inner: VectorStore) -> None:
        self._inner = inner

    async def upsert(self, chunks: Sequence[Chunk]) -> None:
        await self._inner.upsert(chunks)

    async def search(
        self, embedding: Embedding, *, top_k: int, filters: Mapping[str, str] | None = None
    ) -> list[ScoredChunk]:
        with metrics.VECTOR_SEARCH_LATENCY.time():
            return await self._inner.search(embedding, top_k=top_k, filters=filters)

    async def delete_by_document(self, document_id: DocumentId) -> None:
        await self._inner.delete_by_document(document_id)

    async def health(self) -> bool:
        inner_health = getattr(self._inner, "health", None)
        return await inner_health() if inner_health is not None else True

    async def close(self) -> None:
        inner_close = getattr(self._inner, "close", None)
        if inner_close is not None:
            await inner_close()


class MeteredRetriever(Retriever):
    """Times retrieval calls, labelled by the inner retriever's class."""

    def __init__(self, inner: Retriever) -> None:
        self._inner = inner
        self._label = type(inner).__name__

    async def retrieve(self, query: Query) -> list[ScoredChunk]:
        with metrics.RETRIEVAL_LATENCY.labels(retriever=self._label).time():
            return await self._inner.retrieve(query)


class MeteredLLM(LLM):
    """Times generation and records token/cost metrics."""

    def __init__(self, inner: LLM, *, provider: str) -> None:
        self._inner = inner
        self._provider = provider

    async def generate(self, *, prompt: str, system: str | None = None) -> LLMResponse:
        start = time.perf_counter()
        response = await self._inner.generate(prompt=prompt, system=system)
        elapsed = time.perf_counter() - start
        metrics.LLM_LATENCY.labels(provider=self._provider, model=response.model).observe(elapsed)
        if response.usage is not None:
            metrics.LLM_TOKENS.labels(model=response.model, kind="prompt").inc(
                response.usage.prompt_tokens
            )
            metrics.LLM_TOKENS.labels(model=response.model, kind="completion").inc(
                response.usage.completion_tokens
            )
            if response.usage.cost_usd:
                metrics.LLM_COST.labels(model=response.model).inc(response.usage.cost_usd)
        return response


__all__ = ["MeteredEmbedder", "MeteredLLM", "MeteredRetriever", "MeteredVectorStore"]
