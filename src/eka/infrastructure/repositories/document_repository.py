"""SQLAlchemy implementation of the :class:`DocumentRepository` port."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from eka.domain.entities import Document
from eka.domain.exceptions import DocumentNotFoundError
from eka.domain.ports import DocumentRepository
from eka.domain.value_objects import DocumentId
from eka.infrastructure.database.mappers import (
    apply_document,
    document_to_domain,
    document_to_model,
)
from eka.infrastructure.database.models import DocumentModel


class SqlAlchemyDocumentRepository(DocumentRepository):
    """Persists documents (and their chunks) via SQLAlchemy async sessions.

    Each method runs in its own short-lived session and transaction. A
    transaction spanning multiple operations (Unit of Work) is introduced at the
    composition root in a later step.
    """

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def add(self, document: Document) -> None:
        async with self._session_factory() as session, session.begin():
            session.add(document_to_model(document))

    async def update(self, document: Document) -> None:
        async with self._session_factory() as session, session.begin():
            model = await session.get(DocumentModel, document.id.value)
            if model is None:
                raise DocumentNotFoundError(f"Document {document.id} not found.")
            apply_document(model, document)

    async def get(self, document_id: DocumentId) -> Document:
        document = await self.get_or_none(document_id)
        if document is None:
            raise DocumentNotFoundError(f"Document {document_id} not found.")
        return document

    async def get_or_none(self, document_id: DocumentId) -> Document | None:
        async with self._session_factory() as session:
            model = await session.get(DocumentModel, document_id.value)
            return document_to_domain(model) if model is not None else None

    async def list(self, *, limit: int = 50, offset: int = 0) -> list[Document]:
        async with self._session_factory() as session:
            stmt = (
                select(DocumentModel)
                .order_by(DocumentModel.created_at.desc(), DocumentModel.id)
                .limit(limit)
                .offset(offset)
            )
            result = await session.execute(stmt)
            return [document_to_domain(model) for model in result.scalars().all()]

    async def delete(self, document_id: DocumentId) -> None:
        async with self._session_factory() as session, session.begin():
            model = await session.get(DocumentModel, document_id.value)
            if model is None:
                raise DocumentNotFoundError(f"Document {document_id} not found.")
            # ORM-level delete cascades to chunks via the relationship config,
            # independent of database-level foreign-key enforcement.
            await session.delete(model)


__all__ = ["SqlAlchemyDocumentRepository"]
