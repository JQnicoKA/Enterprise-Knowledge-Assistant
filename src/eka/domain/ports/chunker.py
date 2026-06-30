"""Port: text chunking strategy."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    # Imported only for typing to avoid a runtime import cycle between the
    # ``ports`` and ``ingestion`` packages.
    from eka.domain.ingestion.models import ChunkPiece


class Chunker(ABC):
    """Splits cleaned text into retrievable chunks.

    The default :class:`~eka.domain.ingestion.chunking.RecursiveCharacterChunker`
    is dependency-free; a token-aware implementation can be swapped in later
    without touching the ingestion use case.
    """

    @abstractmethod
    def split(self, text: str) -> list[ChunkPiece]:
        """Split ``text`` into ordered chunk pieces."""


__all__ = ["Chunker"]
