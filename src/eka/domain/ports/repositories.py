"""Port: document persistence."""

from __future__ import annotations

from abc import ABC, abstractmethod

from eka.domain.entities import Document
from eka.domain.value_objects import DocumentId


class DocumentRepository(ABC):
    """Persists and retrieves :class:`~eka.domain.entities.Document` aggregates.

    A PostgreSQL/SQLAlchemy implementation is introduced in step 3.
    """

    @abstractmethod
    async def add(self, document: Document) -> None:
        """Persist a new document."""

    @abstractmethod
    async def update(self, document: Document) -> None:
        """Persist changes to an existing document."""

    @abstractmethod
    async def get(self, document_id: DocumentId) -> Document:
        """Return the document, raising ``DocumentNotFoundError`` if absent."""

    @abstractmethod
    async def get_or_none(self, document_id: DocumentId) -> Document | None:
        """Return the document or ``None`` if it does not exist."""

    @abstractmethod
    async def list(self, *, limit: int = 50, offset: int = 0) -> list[Document]:
        """Return a page of documents ordered by creation time (newest first)."""

    @abstractmethod
    async def delete(self, document_id: DocumentId) -> None:
        """Delete the document, raising ``DocumentNotFoundError`` if absent."""


__all__ = ["DocumentRepository"]
