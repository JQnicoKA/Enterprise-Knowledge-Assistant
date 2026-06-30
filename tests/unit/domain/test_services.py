"""Unit tests for domain services."""

from __future__ import annotations

import pytest

from eka.domain.services import (
    ContextBuilder,
    estimate_confidence,
    extract_citation_markers,
    invalid_citation_markers,
)
from tests.support.factories import make_scored_chunk


@pytest.mark.unit
def test_context_builder_numbers_and_cites() -> None:
    chunks = [
        make_scored_chunk(content="Paris is the capital of France.", source="doc://geo"),
        make_scored_chunk(content="The Eiffel Tower is in Paris.", source="doc://landmarks"),
    ]
    built = ContextBuilder().build(chunks)

    assert "[1]" in built.text and "[2]" in built.text
    assert "doc://geo" in built.text
    assert len(built.citations) == 2
    assert [c.marker for c in built.citations] == [1, 2]
    assert built.citations[0].source == "doc://geo"
    assert built.is_empty is False


@pytest.mark.unit
def test_context_builder_respects_char_budget() -> None:
    chunks = [make_scored_chunk(content="x" * 100, source=f"doc://{i}") for i in range(10)]
    built = ContextBuilder(max_context_chars=150).build(chunks)
    # Only the first chunk fits within the tight budget.
    assert len(built.citations) == 1


@pytest.mark.unit
def test_context_builder_empty_input() -> None:
    built = ContextBuilder().build([])
    assert built.is_empty is True
    assert built.text == ""


@pytest.mark.unit
def test_snippet_is_truncated() -> None:
    long = make_scored_chunk(content="y" * 1000)
    built = ContextBuilder(snippet_chars=50).build([long])
    assert built.citations[0].snippet.endswith("…")
    assert len(built.citations[0].snippet) <= 51


@pytest.mark.unit
def test_estimate_confidence_bounds() -> None:
    assert estimate_confidence([]) == 0.0
    high = estimate_confidence([make_scored_chunk(score=5.0)])
    low = estimate_confidence([make_scored_chunk(score=-5.0)])
    assert 0.0 <= low < high <= 1.0


@pytest.mark.unit
def test_invalid_context_builder_config() -> None:
    with pytest.raises(ValueError, match="positive"):
        ContextBuilder(max_context_chars=0)


@pytest.mark.unit
def test_extract_citation_markers() -> None:
    assert extract_citation_markers("Paris [1] is in France [2].") == {1, 2}
    assert extract_citation_markers("no citations here") == set()


@pytest.mark.unit
def test_invalid_citation_markers_flags_out_of_range() -> None:
    # Only markers above the available citation count are invalid.
    assert invalid_citation_markers("uses [1] and [3]", citation_count=2) == {3}
    assert invalid_citation_markers("uses [1] and [2]", citation_count=2) == set()
