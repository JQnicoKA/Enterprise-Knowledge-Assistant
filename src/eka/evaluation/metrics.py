"""Heuristic, dependency-free RAG metrics.

These token-overlap approximations of the Ragas metric family are deterministic
and require no LLM, so they run offline and in CI. They are indicative, not a
substitute for LLM-as-judge scoring; the functions share a common signature so a
higher-fidelity backend can replace them without changing the runner.
"""

from __future__ import annotations

import math
import re
from collections.abc import Sequence

_TOKEN_RE = re.compile(r"\w+", re.UNICODE)

# A small stopword set keeps overlap meaningful (avoids inflation from "the/of").
_STOPWORDS = frozenset(
    {
        "the",
        "a",
        "an",
        "is",
        "are",
        "was",
        "were",
        "be",
        "been",
        "of",
        "to",
        "in",
        "on",
        "at",
        "and",
        "or",
        "for",
        "with",
        "as",
        "by",
        "it",
        "its",
        "this",
        "that",
        "these",
        "those",
        "from",
        "into",
        "what",
        "which",
        "who",
        "how",
        "when",
        "where",
        "why",
        "do",
        "does",
        "did",
    }
)


def tokens(text: str) -> set[str]:
    """Content tokens (lowercased, stopwords removed)."""
    return {tok for tok in _TOKEN_RE.findall(text.lower()) if tok not in _STOPWORDS}


def _clamp01(value: float) -> float:
    return max(0.0, min(1.0, value))


def answer_relevancy(question: str, answer: str) -> float:
    """Cosine token overlap between question and answer (on-topic-ness)."""
    q, a = tokens(question), tokens(answer)
    if not q or not a:
        return 0.0
    return _clamp01(len(q & a) / math.sqrt(len(q) * len(a)))


def faithfulness(answer: str, contexts: Sequence[str]) -> float:
    """Fraction of answer tokens supported by the retrieved context (grounding)."""
    a = tokens(answer)
    if not a:
        return 0.0
    context_tokens = set().union(*(tokens(c) for c in contexts)) if contexts else set()
    return _clamp01(len(a & context_tokens) / len(a))


def context_precision(contexts: Sequence[str], ground_truth: str) -> float:
    """Fraction of retrieved contexts that share content with the ground truth."""
    if not contexts:
        return 0.0
    gt = tokens(ground_truth)
    if not gt:
        return 0.0
    relevant = sum(1 for c in contexts if tokens(c) & gt)
    return _clamp01(relevant / len(contexts))


def context_recall(contexts: Sequence[str], ground_truth: str) -> float:
    """Fraction of ground-truth tokens covered by the retrieved context."""
    gt = tokens(ground_truth)
    if not gt:
        return 0.0
    context_tokens = set().union(*(tokens(c) for c in contexts)) if contexts else set()
    return _clamp01(len(gt & context_tokens) / len(gt))


__all__ = [
    "answer_relevancy",
    "context_precision",
    "context_recall",
    "faithfulness",
    "tokens",
]
