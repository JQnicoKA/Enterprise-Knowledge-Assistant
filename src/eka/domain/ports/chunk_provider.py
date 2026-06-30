"""Port: a source of chunks to index for lexical retrieval."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from eka.domain.entities import Chunk


class ChunkProvider(ABC):
    """Supplies the corpus of chunks for a lexical (BM25) index.

    Decoupling the corpus source from the retriever lets BM25 be built from the
    document repository in production and from a fixture in tests.
    """

    @abstractmethod
    async def iter_chunks(self) -> list[Chunk]:
        """Return all chunks that should be searchable."""


__all__ = ["ChunkProvider"]
