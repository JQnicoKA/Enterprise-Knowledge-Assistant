"""Unit tests for the text cleaner."""

from __future__ import annotations

import pytest

from eka.domain.ingestion.cleaning import TextCleaner


@pytest.mark.unit
def test_normalises_line_endings_and_trims() -> None:
    cleaner = TextCleaner()
    assert cleaner.clean("a\r\nb\r\n") == "a\nb"


@pytest.mark.unit
def test_collapses_blank_lines() -> None:
    cleaner = TextCleaner()
    assert cleaner.clean("a\n\n\n\n\nb") == "a\n\nb"


@pytest.mark.unit
def test_strips_control_characters_but_keeps_tabs() -> None:
    cleaner = TextCleaner()
    cleaned = cleaner.clean("hello\x00\x07\tworld")
    assert cleaned == "hello\tworld"


@pytest.mark.unit
def test_preserves_indentation() -> None:
    # Intra-line whitespace (code indentation) must be preserved.
    cleaner = TextCleaner()
    code = "def f():\n    return 1"
    assert cleaner.clean(code) == code


@pytest.mark.unit
def test_empty_input() -> None:
    assert TextCleaner().clean("") == ""
    assert TextCleaner().clean("   \n  ") == ""
