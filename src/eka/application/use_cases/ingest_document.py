"""Use case: ingest a source into persisted, chunked documents.

Pipeline: ``LoadRequest -> load -> clean -> chunk -> Document(+chunks) -> persist``.
Embedding and vector indexing are added in step 5; documents therefore remain in
the ``PENDING`` state after ingestion, awaiting indexing.
"""

from __future__ import annotations

from eka.core.exceptions import ValidationError
from eka.core.logging import get_logger
from eka.domain.entities import Chunk, Document
from eka.domain.ingestion.cleaning import TextCleaner
from eka.domain.ingestion.models import LoadRequest, RawDocument
from eka.domain.ports import Chunker, DocumentLoader, DocumentRepository
from eka.domain.value_objects import ChunkLocation

_logger = get_logger("eka.usecase.ingest")


class IngestDocumentUseCase:
    """Loads, cleans, chunks and persists documents from a source."""

    def __init__(
        self,
        *,
        loader: DocumentLoader,
        chunker: Chunker,
        repository: DocumentRepository,
        cleaner: TextCleaner | None = None,
    ) -> None:
        self._loader = loader
        self._chunker = chunker
        self._repository = repository
        self._cleaner = cleaner or TextCleaner()

    async def execute(self, request: LoadRequest) -> list[Document]:
        """Ingest the request and return the persisted documents."""
        raw_documents = await self._loader.load(request)
        if not raw_documents:
            raise ValidationError("No content could be extracted from the source.")

        documents: list[Document] = []
        for raw in raw_documents:
            document = self._build_document(raw)
            if document is None:
                continue
            await self._repository.add(document)
            documents.append(document)

        _logger.info(
            "ingestion_completed",
            source_type=str(request.source_type),
            documents=len(documents),
            total_chunks=sum(doc.chunk_count for doc in documents),
        )
        if not documents:
            raise ValidationError("Source produced no non-empty content to ingest.")
        return documents

    def _build_document(self, raw: RawDocument) -> Document | None:
        cleaned = self._cleaner.clean(raw.content)
        if not cleaned:
            return None

        document = Document.create(
            source_type=raw.source_type,
            metadata=raw.metadata,
            content=cleaned,
        )
        for piece in self._chunker.split(cleaned):
            document.add_chunk(
                Chunk.create(
                    document_id=document.id,
                    content=piece.text,
                    location=ChunkLocation(
                        chunk_index=piece.index,
                        char_start=piece.char_start,
                        char_end=piece.char_end,
                    ),
                    metadata=raw.metadata,
                )
            )

        if document.chunk_count == 0:
            return None
        return document


__all__ = ["IngestDocumentUseCase"]
