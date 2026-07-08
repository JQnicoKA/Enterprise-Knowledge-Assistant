"""Unit tests for the PDF letter-spacing repair heuristic."""

from __future__ import annotations

import pytest

from eka.infrastructure.loaders.pdf_extract import repair_letter_spacing


@pytest.mark.unit
def test_repairs_letter_spaced_words() -> None:
    # Two words separated by a double space, letters by single spaces.
    assert repair_letter_spacing("D a t a  S c i e n c e") == "Data Science"


@pytest.mark.unit
def test_repairs_a_realistic_cv_line() -> None:
    garbled = "V a r i n o r  N e u c h a t e l"
    assert repair_letter_spacing(garbled) == "Varinor Neuchatel"


@pytest.mark.unit
def test_leaves_normal_text_untouched() -> None:
    normal = "Nicolas worked as a Data Scientist at Varinor in Neuchatel."
    assert repair_letter_spacing(normal) == normal


@pytest.mark.unit
def test_leaves_short_lines_untouched() -> None:
    # Fewer than 4 tokens: not enough signal, leave as-is.
    assert repair_letter_spacing("A B C") == "A B C"


@pytest.mark.unit
def test_handles_multiline_and_empty() -> None:
    assert repair_letter_spacing("") == ""
    text = "P y t h o n  S Q L\nNormal sentence stays intact here."
    repaired = repair_letter_spacing(text)
    assert repaired.splitlines()[0] == "Python SQL"
    assert repaired.splitlines()[1] == "Normal sentence stays intact here."
