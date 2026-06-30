"""Unit tests for the recursive character chunker."""

from __future__ import annotations

import pytest

from eka.core.exceptions import ValidationError
from eka.domain.ingestion.chunking import RecursiveCharacterChunker


@pytest.mark.unit
def test_short_text_is_single_chunk() -> None:
    chunker = RecursiveCharacterChunker(chunk_size=100, chunk_overlap=10)
    pieces = chunker.split("hello world")
    assert len(pieces) == 1
    assert pieces[0].text == "hello world"
    assert pieces[0].index == 0


@pytest.mark.unit
def test_empty_and_blank_text() -> None:
    chunker = RecursiveCharacterChunker()
    assert chunker.split("") == []
    assert chunker.split("    \n   ") == []


@pytest.mark.unit
def test_splits_with_overlap_and_indices() -> None:
    chunker = RecursiveCharacterChunker(chunk_size=20, chunk_overlap=5)
    text = "abcdefghij klmnopqrst uvwxyz0123 456789"
    pieces = chunker.split(text)

    assert len(pieces) > 1
    assert [p.index for p in pieces] == list(range(len(pieces)))
    # Offsets must point back to the original text.
    for piece in pieces:
        assert text[piece.char_start : piece.char_end] == piece.text


@pytest.mark.unit
def test_prefers_paragraph_boundaries() -> None:
    chunker = RecursiveCharacterChunker(chunk_size=30, chunk_overlap=0)
    text = "First paragraph here.\n\nSecond paragraph follows on."
    pieces = chunker.split(text)
    # The first chunk should break at the paragraph boundary, not mid-word.
    assert pieces[0].text == "First paragraph here."


@pytest.mark.unit
def test_makes_progress_on_unsplittable_text() -> None:
    chunker = RecursiveCharacterChunker(chunk_size=10, chunk_overlap=2)
    text = "x" * 35  # no separators at all
    pieces = chunker.split(text)
    assert len(pieces) >= 3
    assert "".join(dict.fromkeys(p.text for p in pieces))  # non-empty, progressed


@pytest.mark.unit
def test_invalid_configuration() -> None:
    with pytest.raises(ValidationError):
        RecursiveCharacterChunker(chunk_size=0)
    with pytest.raises(ValidationError):
        RecursiveCharacterChunker(chunk_size=10, chunk_overlap=10)
    with pytest.raises(ValidationError):
        RecursiveCharacterChunker(chunk_size=10, chunk_overlap=-1)
