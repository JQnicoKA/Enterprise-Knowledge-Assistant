"""Domain services: logic that spans multiple entities/value objects.

Kept as pure, deterministic functions/classes so they are trivial to unit test
and free of any infrastructure concern.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

from eka.domain.entities import ScoredChunk
from eka.domain.value_objects import Citation, clamp01, logistic

_CITATION_MARKER = re.compile(r"\[(\d+)\]")

DEFAULT_MAX_CONTEXT_CHARS = 8000
DEFAULT_SNIPPET_CHARS = 240


@dataclass(frozen=True, slots=True)
class BuiltContext:
    """The prompt-ready context plus the citations it is built from."""

    text: str
    citations: list[Citation]

    @property
    def is_empty(self) -> bool:
        """Whether any context was assembled."""
        return not self.citations


class ContextBuilder:
    """Assembles a numbered, citation-ready context block from scored chunks.

    Each chunk is rendered with a bracketed marker (``[1]``, ``[2]`` ...) that
    the LLM is instructed to cite and the UI can map back to a source. Chunks are
    added in order until the character budget is exhausted, guaranteeing the
    prompt stays within bounds.
    """

    def __init__(
        self,
        *,
        max_context_chars: int = DEFAULT_MAX_CONTEXT_CHARS,
        snippet_chars: int = DEFAULT_SNIPPET_CHARS,
    ) -> None:
        if max_context_chars < 1:
            raise ValueError("max_context_chars must be positive.")
        self._max_context_chars = max_context_chars
        self._snippet_chars = snippet_chars

    def build(self, scored_chunks: Sequence[ScoredChunk]) -> BuiltContext:
        """Build the context block and matching citations."""
        blocks: list[str] = []
        citations: list[Citation] = []
        used_chars = 0

        for scored in scored_chunks:
            chunk = scored.chunk
            marker = len(citations) + 1
            block = f"[{marker}] (source: {chunk.metadata.source})\n{chunk.content}"
            if used_chars + len(block) > self._max_context_chars and blocks:
                break
            blocks.append(block)
            used_chars += len(block)
            citations.append(
                Citation(
                    marker=marker,
                    document_id=chunk.document_id,
                    chunk_id=chunk.id,
                    source=chunk.metadata.source,
                    snippet=self._snippet(chunk.content),
                    score=scored.score,
                    location=chunk.location,
                )
            )

        return BuiltContext(text="\n\n".join(blocks), citations=citations)

    def _snippet(self, content: str) -> str:
        text = content.strip().replace("\n", " ")
        if len(text) <= self._snippet_chars:
            return text
        return text[: self._snippet_chars].rstrip() + "…"


def estimate_confidence(scored_chunks: Sequence[ScoredChunk], *, top_n: int = 3) -> float:
    """Estimate answer confidence from retrieval/rerank scores.

    Heuristic placeholder (refined in steps 7/10): the mean of the top ``top_n``
    scores is squashed through a logistic function so unbounded scores (e.g.
    cross-encoder logits) map into ``[0, 1]``. Returns ``0.0`` with no evidence.
    """
    if not scored_chunks:
        return 0.0
    top = sorted((sc.score for sc in scored_chunks), reverse=True)[:top_n]
    mean_score = sum(top) / len(top)
    return clamp01(logistic(mean_score))


def extract_citation_markers(text: str) -> set[int]:
    """Return the set of bracketed citation markers (e.g. ``[1]``) used in text."""
    return {int(match) for match in _CITATION_MARKER.findall(text)}


def invalid_citation_markers(text: str, citation_count: int) -> set[int]:
    """Return markers referenced in ``text`` that have no matching citation.

    A non-empty result means the LLM cited a source that was not provided -- a
    hallucinated citation worth flagging for observability.
    """
    used = extract_citation_markers(text)
    return {marker for marker in used if marker < 1 or marker > citation_count}


__all__ = [
    "BuiltContext",
    "ContextBuilder",
    "estimate_confidence",
    "extract_citation_markers",
    "invalid_citation_markers",
]
