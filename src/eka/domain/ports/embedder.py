"""Port: text embedding provider."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence

from eka.domain.value_objects import Embedding


class Embedder(ABC):
    """Turns text into dense vector embeddings.

    Implementations (Sentence-Transformers, OpenAI, ...) live in the
    infrastructure layer and are introduced in step 5.
    """

    @property
    @abstractmethod
    def dimension(self) -> int:
        """Dimensionality of the embeddings produced by this embedder."""

    @abstractmethod
    async def embed_documents(self, texts: Sequence[str]) -> list[Embedding]:
        """Embed a batch of document chunks, preserving input order."""

    @abstractmethod
    async def embed_query(self, text: str) -> Embedding:
        """Embed a single query string."""


__all__ = ["Embedder"]
