"""Embedder adapters implementing the :class:`~eka.domain.ports.Embedder` port."""

from __future__ import annotations

from eka.infrastructure.embeddings.factory import create_embedder
from eka.infrastructure.embeddings.hashing_embedder import HashingEmbedder
from eka.infrastructure.embeddings.sentence_transformer_embedder import (
    SentenceTransformerEmbedder,
)

__all__ = ["HashingEmbedder", "SentenceTransformerEmbedder", "create_embedder"]
