"""Optional test for the Sentence-Transformers embedder.

Skipped entirely unless the ``ml`` extra is installed. When present, it verifies
the adapter produces sensible, semantically meaningful embeddings.
"""

from __future__ import annotations

import pytest

pytest.importorskip("sentence_transformers", reason="install the 'ml' extra to run this test")

from eka.infrastructure.embeddings import SentenceTransformerEmbedder

pytestmark = pytest.mark.slow


async def test_embeds_with_expected_dimension() -> None:
    embedder = SentenceTransformerEmbedder()
    embedding = await embedder.embed_query("hello world")
    assert embedding.dimension == embedder.dimension
    assert embedding.dimension > 0


async def test_semantic_similarity_orders_sensibly() -> None:
    embedder = SentenceTransformerEmbedder()
    base, close, far = await embedder.embed_documents(
        ["a cat sat on the mat", "a kitten rested on a rug", "quarterly tax regulations"]
    )

    def dot(a: tuple[float, ...], b: tuple[float, ...]) -> float:
        return sum(x * y for x, y in zip(a, b, strict=True))

    assert dot(base.vector, close.vector) > dot(base.vector, far.vector)
