"""Load evaluation samples from a JSON file."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from eka.core.exceptions import ValidationError
from eka.evaluation.models import EvaluationSample


def load_samples(path: str | Path) -> list[EvaluationSample]:
    """Load samples from a JSON file (a list of objects).

    Each object requires ``question`` and may include ``ground_truth_answer``,
    ``relevant_sources``, ``top_k``, ``rerank_top_k`` and ``filters``.
    """
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValidationError("Evaluation dataset must be a JSON list of samples.")
    return [_to_sample(item) for item in raw]


def _to_sample(item: dict[str, Any]) -> EvaluationSample:
    if "question" not in item:
        raise ValidationError("Each evaluation sample requires a 'question'.")
    return EvaluationSample(
        question=item["question"],
        ground_truth_answer=item.get("ground_truth_answer"),
        relevant_sources=tuple(item.get("relevant_sources", [])),
        top_k=item.get("top_k", 5),
        rerank_top_k=item.get("rerank_top_k"),
        filters=dict(item.get("filters", {})),
    )


__all__ = ["load_samples"]
