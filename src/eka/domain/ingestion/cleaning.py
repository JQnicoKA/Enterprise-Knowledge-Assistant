"""Text cleaning utilities.

Cleaning is deliberately conservative: it normalises Unicode and line endings,
removes control characters, trims trailing whitespace per line and collapses
runs of blank lines -- but it does **not** collapse intra-line whitespace, so
source-code indentation (from GitHub ingestion) is preserved.
"""

from __future__ import annotations

import re
import unicodedata

_BLANK_LINES = re.compile(r"\n{3,}")


class TextCleaner:
    """Normalises extracted text for downstream chunking and embedding."""

    def __init__(
        self, *, normalize_unicode: bool = True, collapse_blank_lines: bool = True
    ) -> None:
        self._normalize_unicode = normalize_unicode
        self._collapse_blank_lines = collapse_blank_lines

    def clean(self, text: str) -> str:
        """Return a cleaned copy of ``text`` (empty string for falsy input)."""
        if not text:
            return ""

        if self._normalize_unicode:
            text = unicodedata.normalize("NFC", text)

        text = text.replace("\r\n", "\n").replace("\r", "\n")
        text = self._strip_control_chars(text)
        text = "\n".join(line.rstrip() for line in text.split("\n"))

        if self._collapse_blank_lines:
            text = _BLANK_LINES.sub("\n\n", text)

        return text.strip()

    @staticmethod
    def _strip_control_chars(text: str) -> str:
        return "".join(
            ch for ch in text if ch in ("\n", "\t") or unicodedata.category(ch)[0] != "C"
        )


__all__ = ["TextCleaner"]
