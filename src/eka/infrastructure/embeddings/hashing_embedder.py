"""Dependency-free hashing embedder.

Maps text to a fixed-size vector via the *hashing trick*: each token is hashed
to a dimension and a sign, and the resulting vector is L2-normalised. It is
deterministic and requires no model download, which makes the full RAG pipeline
runnable offline (local dev, CI). It is **not** semantically rich -- use
:class:`~eka.infrastructure.embeddings.sentence_transformer_embedder.SentenceTransformerEmbedder`
in production for quality retrieval.
"""

from __future__ import annotations

import hashlib
import math
import re
from collections.abc import Sequence

from eka.core.exceptions import ValidationError
from eka.domain.ports import Embedder
from eka.domain.value_objects import Embedding

_TOKEN_RE = re.compile(r"\w+", re.UNICODE)


class HashingEmbedder(Embedder):
    """A deterministic, normalised hashing-trick embedder."""

    def __init__(self, dimension: int = 256) -> None:
        if dimension < 1:
            raise ValidationError("Embedding dimension must be positive.")
        self._dimension = dimension

    @property
    def dimension(self) -> int:
        return self._dimension

    async def embed_documents(self, texts: Sequence[str]) -> list[Embedding]:
        return [self._embed(text) for text in texts]

    async def embed_query(self, text: str) -> Embedding:
        return self._embed(text)

    def _embed(self, text: str) -> Embedding:
        vector = [0.0] * self._dimension
        for token in _TOKEN_RE.findall(text.lower()):
            digest = hashlib.md5(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "little") % self._dimension
            sign = 1.0 if digest[4] & 1 else -1.0
            vector[index] += sign
        return Embedding(self._normalize(vector))

    def _normalize(self, vector: list[float]) -> tuple[float, ...]:
        norm = math.sqrt(sum(value * value for value in vector))
        if norm == 0.0:
            # Empty/whitespace input: return a valid unit vector.
            uniform = 1.0 / math.sqrt(self._dimension)
            return tuple(uniform for _ in range(self._dimension))
        return tuple(value / norm for value in vector)


__all__ = ["HashingEmbedder"]
