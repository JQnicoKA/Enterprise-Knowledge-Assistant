"""Use case: embed a document's chunks and index them in the vector store.

Transitions the document ``PENDING/FAILED -> PROCESSING -> INDEXED`` (or
``FAILED`` on error). Embedding and indexing happen against the domain ports, so
the use case is agnostic to the concrete embedder and vector store.
"""

from __future__ import annotations

from eka.core.logging import get_logger
from eka.domain.entities import Document
from eka.domain.ports import DocumentRepository, Embedder, VectorStore
from eka.domain.value_objects import DocumentId

_logger = get_logger("eka.usecase.index")


class IndexDocumentUseCase:
    """Embeds a document's chunks and upserts them into the vector store."""

    def __init__(
        self,
        *,
        embedder: Embedder,
        vector_store: VectorStore,
        repository: DocumentRepository,
    ) -> None:
        self._embedder = embedder
        self._vector_store = vector_store
        self._repository = repository

    async def execute(self, document_id: DocumentId) -> Document:
        """Index the document identified by ``document_id`` and return it."""
        document = await self._repository.get(document_id)
        document.mark_processing()
        await self._repository.update(document)

        try:
            await self._index_chunks(document)
            document.mark_indexed()
        except Exception as exc:
            document.mark_failed(str(exc))
            await self._repository.update(document)
            _logger.error("indexing_failed", document_id=str(document_id), error=str(exc))
            raise

        await self._repository.update(document)
        _logger.info("document_indexed", document_id=str(document_id), chunks=document.chunk_count)
        return document

    async def _index_chunks(self, document: Document) -> None:
        if not document.chunks:
            return
        embeddings = await self._embedder.embed_documents(
            [chunk.content for chunk in document.chunks]
        )
        for chunk, embedding in zip(document.chunks, embeddings, strict=True):
            chunk.attach_embedding(embedding)
        await self._vector_store.upsert(document.chunks)


__all__ = ["IndexDocumentUseCase"]
