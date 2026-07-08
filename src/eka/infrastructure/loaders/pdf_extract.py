"""Robust PDF text extraction.

Some PDFs (typically design/graphic CVs) position each glyph individually, which
makes naive extractors emit letter-spaced text like ``D a t a  S c i e n c e``.
This module extracts with **PyMuPDF** when available (much better layout
handling) and falls back to **pypdf** otherwise, then applies a best-effort
repair for residual letter-spacing.
"""

from __future__ import annotations

import io
import re
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class PdfExtraction:
    """Extracted PDF content plus an optional document title."""

    text: str
    title: str | None


def extract_pdf(data: bytes) -> PdfExtraction:
    """Extract text (and title) from PDF bytes, repairing letter-spacing."""
    result = _extract_with_pymupdf(data)
    if result is None or not result.text.strip():
        result = _extract_with_pypdf(data)
    return PdfExtraction(text=repair_letter_spacing(result.text), title=result.title)


def _extract_with_pymupdf(data: bytes) -> PdfExtraction | None:
    try:
        import pymupdf
    except ImportError:  # pragma: no cover - exercised only without the extra
        return None
    # PyMuPDF ships only partial type hints; treat the entry point as untyped.
    open_document: Any = pymupdf.open
    with open_document(stream=data, filetype="pdf") as document:
        # sort=True orders blocks by position (top→bottom, left→right) instead of
        # by internal draw order — crucial for multi-column / timeline layouts
        # (e.g. design CVs) where naive extraction interleaves the columns.
        text = "\n\n".join(page.get_text("text", sort=True) for page in document)
        raw_title = (document.metadata or {}).get("title")
    title = raw_title.strip() if raw_title and raw_title.strip() else None
    return PdfExtraction(text=text, title=title)


def _extract_with_pypdf(data: bytes) -> PdfExtraction:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(data))
    text = "\n\n".join((page.extract_text() or "") for page in reader.pages)
    raw_title = reader.metadata.title if reader.metadata else None
    return PdfExtraction(text=text, title=raw_title or None)


def repair_letter_spacing(text: str) -> str:
    """Collapse pathologically letter-spaced text back into words.

    Applied per line and only when a line is *mostly* single characters, so
    correctly-extracted text is left untouched. Runs of 2+ spaces are treated as
    word boundaries; single spaces between characters are removed.
    """
    if not text:
        return text
    return "\n".join(_repair_line(line) for line in text.split("\n"))


def _repair_line(line: str) -> str:
    tokens = [tok for tok in line.split(" ") if tok]
    if len(tokens) < 4:
        return line
    single_chars = sum(1 for tok in tokens if len(tok) == 1)
    if single_chars / len(tokens) < 0.6:
        return line  # not pathologically spaced; leave as-is
    collapsed = re.sub(r" {2,}", "\x00", line)  # protect real word boundaries
    collapsed = collapsed.replace(" ", "")  # glue the split letters
    return collapsed.replace("\x00", " ").strip()


__all__ = ["PdfExtraction", "extract_pdf", "repair_letter_spacing"]
