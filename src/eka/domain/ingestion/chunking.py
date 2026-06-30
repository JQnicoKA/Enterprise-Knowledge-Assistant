"""Recursive character-based chunking with overlap and exact offsets.

The splitter walks the text in windows of ``chunk_size`` characters. Instead of
cutting blindly, it backtracks to the nearest natural boundary (paragraph,
newline, sentence, ...) within the window, producing semantically cleaner chunks.
Consecutive chunks overlap by ``chunk_overlap`` characters to preserve context
across boundaries. Each :class:`ChunkPiece` records exact ``char_start`` /
``char_end`` offsets into the input text, which later powers precise citations.
"""

from __future__ import annotations

from eka.core.exceptions import ValidationError
from eka.domain.ingestion.models import ChunkPiece
from eka.domain.ports.chunker import Chunker

# Boundaries are tried in priority order (largest semantic unit first).
DEFAULT_SEPARATORS: tuple[str, ...] = ("\n\n", "\n", ". ", "? ", "! ", "; ", ", ", " ")


class RecursiveCharacterChunker(Chunker):
    """Splits text into overlapping, boundary-aware chunks."""

    def __init__(
        self,
        *,
        chunk_size: int = 1000,
        chunk_overlap: int = 150,
        separators: tuple[str, ...] = DEFAULT_SEPARATORS,
    ) -> None:
        if chunk_size < 1:
            raise ValidationError("chunk_size must be positive.")
        if chunk_overlap < 0:
            raise ValidationError("chunk_overlap must be non-negative.")
        if chunk_overlap >= chunk_size:
            raise ValidationError("chunk_overlap must be smaller than chunk_size.")
        self._chunk_size = chunk_size
        self._chunk_overlap = chunk_overlap
        self._separators = separators

    def split(self, text: str) -> list[ChunkPiece]:
        """Split ``text`` into a list of :class:`ChunkPiece`."""
        if not text or not text.strip():
            return []

        pieces: list[ChunkPiece] = []
        n = len(text)
        start = 0

        while start < n:
            end = min(start + self._chunk_size, n)
            if end < n:
                end = self._find_boundary(text, start, end)

            piece = self._make_piece(text, start, end, index=len(pieces))
            if piece is not None:
                pieces.append(piece)

            if end >= n:
                break

            next_start = end - self._chunk_overlap
            start = next_start if next_start > start else end

        return pieces

    def _find_boundary(self, text: str, start: int, end: int) -> int:
        """Return the best break offset in ``(start, end]`` or ``end`` if none."""
        window = text[start:end]
        for separator in self._separators:
            position = window.rfind(separator)
            if position > 0:
                return start + position + len(separator)
        return end

    @staticmethod
    def _make_piece(text: str, start: int, end: int, *, index: int) -> ChunkPiece | None:
        raw = text[start:end]
        stripped = raw.strip()
        if not stripped:
            return None
        lead = len(raw) - len(raw.lstrip())
        char_start = start + lead
        return ChunkPiece(
            index=index,
            text=stripped,
            char_start=char_start,
            char_end=char_start + len(stripped),
        )


__all__ = ["DEFAULT_SEPARATORS", "RecursiveCharacterChunker"]
