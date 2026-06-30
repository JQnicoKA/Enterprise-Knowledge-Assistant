"""ORM models for documents and chunks.

These are persistence-layer concerns kept separate from the domain entities;
conversion happens in :mod:`eka.infrastructure.database.mappers`. Descriptive
metadata is stored as a JSON blob so :class:`DocumentMetadata` round-trips
without loss.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from eka.infrastructure.database.base import Base
from eka.infrastructure.database.types import JSONColumn


class DocumentModel(Base):
    """Persisted representation of a :class:`~eka.domain.entities.Document`."""

    __tablename__ = "documents"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    source_type: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    content: Mapped[str] = mapped_column(Text, nullable=False, default="")
    meta: Mapped[dict[str, Any]] = mapped_column(JSONColumn, nullable=False, default=dict)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    chunks: Mapped[list[ChunkModel]] = relationship(
        back_populates="document",
        cascade="all, delete-orphan",
        order_by="ChunkModel.chunk_index",
        lazy="selectin",
    )


class ChunkModel(Base):
    """Persisted representation of a :class:`~eka.domain.entities.Chunk`."""

    __tablename__ = "chunks"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    document_id: Mapped[UUID] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    page: Mapped[int | None] = mapped_column(Integer, nullable=True)
    char_start: Mapped[int | None] = mapped_column(Integer, nullable=True)
    char_end: Mapped[int | None] = mapped_column(Integer, nullable=True)
    meta: Mapped[dict[str, Any]] = mapped_column(JSONColumn, nullable=False, default=dict)

    document: Mapped[DocumentModel] = relationship(back_populates="chunks")


__all__ = ["ChunkModel", "DocumentModel"]
