"""RAG evaluation: datasets, metrics, runner and reporting.

The default evaluator uses dependency-free, deterministic heuristics so it runs
offline and in CI. The same ``MetricFn`` seam allows a higher-fidelity
Ragas/DeepEval backend (LLM-as-judge) to be plugged in via the ``eval`` extra.
"""

from __future__ import annotations

from eka.evaluation.datasets import load_samples
from eka.evaluation.evaluator import RagEvaluator
from eka.evaluation.models import CaseResult, EvaluationReport, EvaluationSample

__all__ = [
    "CaseResult",
    "EvaluationReport",
    "EvaluationSample",
    "RagEvaluator",
    "load_samples",
]
