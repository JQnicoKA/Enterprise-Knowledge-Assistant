"""Semantic embedder backed by Sentence-Transformers (optional ``ml`` extra)."""

from __future__ import annotations

import asyncio
from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

from eka.core.exceptions import ConfigurationError
from eka.domain.ports import Embedder
from eka.domain.value_objects import Embedding

if TYPE_CHECKING:
    from sentence_transformers import SentenceTransformer

DEFAULT_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


class SentenceTransformerEmbedder(Embedder):
    """Produces semantic embeddings using a Sentence-Transformers model.

    The heavy ``sentence-transformers`` dependency is imported lazily so the rest
    of the application runs without it. CPU-bound encoding is offloaded to a
    worker thread to avoid blocking the event loop.
    """

    def __init__(
        self,
        model_name: str = DEFAULT_MODEL,
        *,
        device: str | None = None,
        normalize: bool = True,
    ) -> None:
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:  # pragma: no cover - exercised only without the extra
            raise ConfigurationError(
                "sentence-transformers is not installed. Install the 'ml' extra: "
                'pip install -e ".[ml]"'
            ) from exc

        self._model: SentenceTransformer = SentenceTransformer(model_name, device=device)
        self._normalize = normalize
        dimension = self._model.get_sentence_embedding_dimension()
        self._dimension = dimension or len(self._encode(["dimension probe"])[0].vector)

    @property
    def dimension(self) -> int:
        return self._dimension

    async def embed_documents(self, texts: Sequence[str]) -> list[Embedding]:
        return await asyncio.to_thread(self._encode, list(texts))

    async def embed_query(self, text: str) -> Embedding:
        result = await asyncio.to_thread(self._encode, [text])
        return result[0]

    def _encode(self, texts: list[str]) -> list[Embedding]:
        vectors: Any = self._model.encode(
            texts, normalize_embeddings=self._normalize, convert_to_numpy=True
        )
        return [Embedding(tuple(float(value) for value in vector)) for vector in vectors]


__all__ = ["SentenceTransformerEmbedder"]
