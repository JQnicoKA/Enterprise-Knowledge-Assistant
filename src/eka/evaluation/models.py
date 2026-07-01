"""Value objects for the evaluation pipeline."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any


@dataclass(frozen=True, slots=True)
class EvaluationSample:
    """One evaluation question with optional ground truth.

    ``ground_truth_answer`` enables the reference-based metrics (context
    precision/recall); reference-free metrics (faithfulness, answer relevancy)
    are always computed.
    """

    question: str
    ground_truth_answer: str | None = None
    relevant_sources: tuple[str, ...] = ()
    top_k: int = 5
    rerank_top_k: int | None = None
    filters: Mapping[str, str] = field(default_factory=dict)


@dataclass(slots=True)
class CaseResult:
    """The evaluation outcome for a single sample."""

    question: str
    answer: str
    contexts: list[str]
    sources: list[str]
    scores: dict[str, float]
    latency_ms: float
    cost_usd: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "question": self.question,
            "answer": self.answer,
            "sources": self.sources,
            "scores": {k: round(v, 4) for k, v in self.scores.items()},
            "latency_ms": self.latency_ms,
            "cost_usd": self.cost_usd,
        }


@dataclass(slots=True)
class EvaluationReport:
    """Aggregated evaluation results across all samples."""

    cases: list[CaseResult]
    aggregates: dict[str, float]
    generated_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    @property
    def count(self) -> int:
        """Number of evaluated cases."""
        return len(self.cases)

    def to_dict(self) -> dict[str, Any]:
        return {
            "generated_at": self.generated_at.isoformat(),
            "count": self.count,
            "aggregates": {k: round(v, 4) for k, v in self.aggregates.items()},
            "cases": [case.to_dict() for case in self.cases],
        }


__all__ = ["CaseResult", "EvaluationReport", "EvaluationSample"]
