"""Chunk provider backed by the document repository."""

from __future__ import annotations

from eka.domain.entities import Chunk
from eka.domain.ports import ChunkProvider, DocumentRepository


class RepositoryChunkProvider(ChunkProvider):
    """Gathers all chunks by paging through the document repository."""

    def __init__(self, repository: DocumentRepository, *, page_size: int = 200) -> None:
        self._repository = repository
        self._page_size = page_size

    async def iter_chunks(self) -> list[Chunk]:
        chunks: list[Chunk] = []
        offset = 0
        while True:
            documents = await self._repository.list(limit=self._page_size, offset=offset)
            if not documents:
                break
            for document in documents:
                chunks.extend(document.chunks)
            if len(documents) < self._page_size:
                break
            offset += self._page_size
        return chunks


__all__ = ["RepositoryChunkProvider"]
