"""Unit tests for the hashing embedder."""

from __future__ import annotations

import math

import pytest

from eka.core.exceptions import ValidationError
from eka.infrastructure.embeddings import HashingEmbedder


@pytest.mark.unit
async def test_dimension_and_determinism() -> None:
    embedder = HashingEmbedder(dimension=64)
    assert embedder.dimension == 64

    a = await embedder.embed_query("hello world")
    b = await embedder.embed_query("hello world")
    assert a == b
    assert a.dimension == 64


@pytest.mark.unit
async def test_vectors_are_unit_normalised() -> None:
    embedder = HashingEmbedder(dimension=128)
    vector = (await embedder.embed_query("some meaningful text here")).vector
    assert math.isclose(math.sqrt(sum(v * v for v in vector)), 1.0, rel_tol=1e-9)


@pytest.mark.unit
async def test_empty_text_returns_valid_unit_vector() -> None:
    embedder = HashingEmbedder(dimension=16)
    vector = (await embedder.embed_query("   ")).vector
    assert math.isclose(math.sqrt(sum(v * v for v in vector)), 1.0, rel_tol=1e-9)


@pytest.mark.unit
async def test_different_text_differs() -> None:
    embedder = HashingEmbedder(dimension=256)
    a = await embedder.embed_query("cats and dogs")
    b = await embedder.embed_query("quantum chromodynamics")
    assert a != b


@pytest.mark.unit
async def test_embed_documents_preserves_order() -> None:
    embedder = HashingEmbedder(dimension=32)
    texts = ["alpha", "beta", "gamma"]
    embeddings = await embedder.embed_documents(texts)
    assert len(embeddings) == 3
    assert embeddings[0] == await embedder.embed_query("alpha")


@pytest.mark.unit
def test_invalid_dimension() -> None:
    with pytest.raises(ValidationError):
        HashingEmbedder(dimension=0)
