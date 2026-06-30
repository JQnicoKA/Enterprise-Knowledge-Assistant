"""Embedder factory: build the configured embedder from settings."""

from __future__ import annotations

from eka.core.config import Settings
from eka.domain.ports import Embedder
from eka.infrastructure.embeddings.hashing_embedder import HashingEmbedder
from eka.infrastructure.embeddings.sentence_transformer_embedder import (
    SentenceTransformerEmbedder,
)


def create_embedder(settings: Settings) -> Embedder:
    """Instantiate the embedder named by ``settings.llm.embedding_provider``."""
    if settings.llm.embedding_provider == "sentence_transformer":
        return SentenceTransformerEmbedder(settings.llm.embedding_model)
    return HashingEmbedder(dimension=settings.llm.embedding_dimension)


__all__ = ["create_embedder"]
