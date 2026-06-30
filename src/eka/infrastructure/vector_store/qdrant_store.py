"""Qdrant-backed vector store.

Each chunk is stored as a point whose payload is self-sufficient: it carries the
content, location and metadata needed to rebuild a :class:`ScoredChunk` on
search, so retrieval results can be cited without a second database lookup.
"""

from __future__ import annotations

import uuid
from collections.abc import Mapping, Sequence
from typing import Any

from qdrant_client import AsyncQdrantClient, models

from eka.core.config import Settings
from eka.core.exceptions import ValidationError
from eka.core.logging import get_logger
from eka.domain.entities import Chunk, ScoredChunk
from eka.domain.ports import VectorStore
from eka.domain.value_objects import (
    ChunkId,
    ChunkLocation,
    DocumentId,
    DocumentMetadata,
    Embedding,
)

_logger = get_logger("eka.vectorstore.qdrant")

_DISTANCES = {
    "cosine": models.Distance.COSINE,
    "dot": models.Distance.DOT,
    "euclid": models.Distance.EUCLID,
}

_DOCUMENT_ID_KEY = "document_id"


class QdrantVectorStore(VectorStore):
    """Stores and searches embedded chunks in a Qdrant collection."""

    def __init__(
        self,
        client: AsyncQdrantClient,
        *,
        collection: str,
        vector_size: int,
        distance: str = "cosine",
    ) -> None:
        if distance not in _DISTANCES:
            raise ValidationError(f"Unsupported distance '{distance}'.")
        self._client = client
        self._collection = collection
        self._vector_size = vector_size
        self._distance = _DISTANCES[distance]
        self._ready = False

    # -- Construction helpers ---------------------------------------------
    @classmethod
    def in_memory(
        cls, *, collection: str, vector_size: int, distance: str = "cosine"
    ) -> QdrantVectorStore:
        """Build a store backed by an in-memory Qdrant (tests/local)."""
        return cls(
            AsyncQdrantClient(location=":memory:"),
            collection=collection,
            vector_size=vector_size,
            distance=distance,
        )

    @classmethod
    def from_settings(cls, settings: Settings, *, vector_size: int) -> QdrantVectorStore:
        """Build a store connected to the configured Qdrant server."""
        api_key = settings.qdrant.api_key.get_secret_value() if settings.qdrant.api_key else None
        client = AsyncQdrantClient(
            url=settings.qdrant.url,
            api_key=api_key,
            prefer_grpc=settings.qdrant.prefer_grpc,
        )
        return cls(client, collection=settings.qdrant.collection, vector_size=vector_size)

    # -- VectorStore port --------------------------------------------------
    async def upsert(self, chunks: Sequence[Chunk]) -> None:
        items = list(chunks)
        if not items:
            return
        await self._ensure_collection()
        points = [self._to_point(chunk) for chunk in items]
        await self._client.upsert(collection_name=self._collection, points=points)
        _logger.info("vectors_upserted", count=len(points), collection=self._collection)

    async def search(
        self,
        embedding: Embedding,
        *,
        top_k: int,
        filters: Mapping[str, str] | None = None,
    ) -> list[ScoredChunk]:
        await self._ensure_collection()
        response = await self._client.query_points(
            collection_name=self._collection,
            query=list(embedding.vector),
            limit=top_k,
            query_filter=self._build_filter(filters),
            with_payload=True,
        )
        return [self._to_scored_chunk(point) for point in response.points]

    async def delete_by_document(self, document_id: DocumentId) -> None:
        await self._ensure_collection()
        await self._client.delete(
            collection_name=self._collection,
            points_selector=models.FilterSelector(
                filter=models.Filter(
                    must=[
                        models.FieldCondition(
                            key=_DOCUMENT_ID_KEY,
                            match=models.MatchValue(value=str(document_id.value)),
                        )
                    ]
                )
            ),
        )

    async def health(self) -> bool:
        """Return ``True`` if the Qdrant backend is reachable."""
        try:
            await self._client.get_collections()
            return True
        except Exception as exc:
            _logger.warning("qdrant_health_failed", error=str(exc))
            return False

    async def close(self) -> None:
        """Close the underlying Qdrant client."""
        await self._client.close()

    # -- Internals ---------------------------------------------------------
    async def _ensure_collection(self) -> None:
        if self._ready:
            return
        if not await self._client.collection_exists(self._collection):
            await self._client.create_collection(
                collection_name=self._collection,
                vectors_config=models.VectorParams(size=self._vector_size, distance=self._distance),
            )
        self._ready = True

    def _to_point(self, chunk: Chunk) -> models.PointStruct:
        if chunk.embedding is None:
            raise ValidationError(f"Chunk {chunk.id} has no embedding; cannot index it.")
        if chunk.embedding.dimension != self._vector_size:
            raise ValidationError(
                f"Embedding dimension {chunk.embedding.dimension} does not match "
                f"collection size {self._vector_size}."
            )
        return models.PointStruct(
            id=str(chunk.id.value),
            vector=list(chunk.embedding.vector),
            payload=_chunk_payload(chunk),
        )

    @staticmethod
    def _build_filter(filters: Mapping[str, str] | None) -> models.Filter | None:
        if not filters:
            return None
        return models.Filter(
            must=[
                models.FieldCondition(key=key, match=models.MatchValue(value=value))
                for key, value in filters.items()
            ]
        )

    @staticmethod
    def _to_scored_chunk(point: models.ScoredPoint) -> ScoredChunk:
        payload: dict[str, Any] = point.payload or {}
        chunk = Chunk(
            id=ChunkId(uuid.UUID(str(point.id))),
            document_id=DocumentId(uuid.UUID(payload[_DOCUMENT_ID_KEY])),
            content=payload["content"],
            location=ChunkLocation(
                chunk_index=payload.get("chunk_index", 0),
                page=payload.get("page"),
                char_start=payload.get("char_start"),
                char_end=payload.get("char_end"),
            ),
            metadata=DocumentMetadata(
                source=payload["source"],
                title=payload.get("title"),
                author=payload.get("author"),
                language=payload.get("language"),
                tags=tuple(payload.get("tags", [])),
                extra=dict(payload.get("extra", {})),
            ),
            embedding=None,
        )
        return ScoredChunk(chunk=chunk, score=point.score, method="vector")


def _chunk_payload(chunk: Chunk) -> dict[str, Any]:
    metadata = chunk.metadata
    return {
        _DOCUMENT_ID_KEY: str(chunk.document_id.value),
        "content": chunk.content,
        "chunk_index": chunk.location.chunk_index,
        "page": chunk.location.page,
        "char_start": chunk.location.char_start,
        "char_end": chunk.location.char_end,
        "source": metadata.source,
        "title": metadata.title,
        "author": metadata.author,
        "language": metadata.language,
        "tags": list(metadata.tags),
        "extra": dict(metadata.extra),
    }


__all__ = ["QdrantVectorStore"]
