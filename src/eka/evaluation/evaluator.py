"""RAG evaluator: runs samples through the pipeline and scores the results."""

from __future__ import annotations

from collections.abc import Sequence

from eka.application.dto import AskQuestionInput
from eka.application.use_cases import AskQuestionUseCase
from eka.core.logging import get_logger
from eka.domain.entities import Query
from eka.domain.ports import Retriever
from eka.evaluation import metrics
from eka.evaluation.models import CaseResult, EvaluationReport, EvaluationSample

_logger = get_logger("eka.evaluation")


class RagEvaluator:
    """Evaluates the RAG pipeline against a set of samples.

    Retrieval is run once per sample to capture the full context (for grounding
    metrics), and the ask use case is run to obtain the cited answer plus latency
    and cost.
    """

    def __init__(self, *, retriever: Retriever, ask_use_case: AskQuestionUseCase) -> None:
        self._retriever = retriever
        self._ask_use_case = ask_use_case

    async def evaluate(self, samples: Sequence[EvaluationSample]) -> EvaluationReport:
        """Run every sample and return an aggregated report."""
        cases = [await self._evaluate_one(sample) for sample in samples]
        report = EvaluationReport(cases=cases, aggregates=_aggregate(cases))
        _logger.info("evaluation_completed", cases=len(cases), aggregates=report.aggregates)
        return report

    async def _evaluate_one(self, sample: EvaluationSample) -> CaseResult:
        query = Query(
            text=sample.question,
            top_k=sample.top_k,
            rerank_top_k=sample.rerank_top_k,
            filters=sample.filters,
        )
        retrieved = await self._retriever.retrieve(query)
        contexts = [sc.chunk.content for sc in retrieved]
        sources = [sc.chunk.metadata.source for sc in retrieved]

        answer = await self._ask_use_case.execute(
            AskQuestionInput(
                question=sample.question,
                top_k=sample.top_k,
                rerank_top_k=sample.rerank_top_k,
                filters=dict(sample.filters),
            )
        )

        scores = self._score(sample, answer.text, contexts)
        return CaseResult(
            question=sample.question,
            answer=answer.text,
            contexts=contexts,
            sources=sources,
            scores=scores,
            latency_ms=answer.latency_ms,
            cost_usd=answer.usage.cost_usd if answer.usage else None,
        )

    @staticmethod
    def _score(sample: EvaluationSample, answer: str, contexts: list[str]) -> dict[str, float]:
        scores = {
            "answer_relevancy": metrics.answer_relevancy(sample.question, answer),
            "faithfulness": metrics.faithfulness(answer, contexts),
        }
        if sample.ground_truth_answer:
            scores["context_precision"] = metrics.context_precision(
                contexts, sample.ground_truth_answer
            )
            scores["context_recall"] = metrics.context_recall(contexts, sample.ground_truth_answer)
        return scores


def _aggregate(cases: Sequence[CaseResult]) -> dict[str, float]:
    if not cases:
        return {}
    aggregates: dict[str, float] = {}
    metric_keys = {key for case in cases for key in case.scores}
    for key in metric_keys:
        values = [case.scores[key] for case in cases if key in case.scores]
        aggregates[key] = sum(values) / len(values)

    aggregates["latency_ms"] = sum(c.latency_ms for c in cases) / len(cases)
    costs = [c.cost_usd for c in cases if c.cost_usd is not None]
    aggregates["cost_usd_total"] = sum(costs) if costs else 0.0
    return aggregates


__all__ = ["RagEvaluator"]
