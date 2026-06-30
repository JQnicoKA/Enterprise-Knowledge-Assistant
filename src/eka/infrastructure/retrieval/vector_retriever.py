"""Vector similarity retriever."""

from __future__ import annotations

from eka.domain.entities import Query, ScoredChunk
from eka.domain.ports import Embedder, Retriever, VectorStore


class VectorRetriever(Retriever):
    """Embeds the query and retrieves the nearest chunks from the vector store."""

    def __init__(self, *, embedder: Embedder, vector_store: VectorStore) -> None:
        self._embedder = embedder
        self._vector_store = vector_store

    async def retrieve(self, query: Query) -> list[ScoredChunk]:
        embedding = await self._embedder.embed_query(query.text)
        return await self._vector_store.search(
            embedding,
            top_k=query.top_k,
            filters=dict(query.filters) or None,
        )


__all__ = ["VectorRetriever"]
