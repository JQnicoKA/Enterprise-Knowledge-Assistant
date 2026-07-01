"""End-to-end evaluation over a real in-memory pipeline."""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest
import pytest_asyncio

from eka.api.container import Container
from eka.core.config import Settings
from eka.domain.ingestion.models import LoadRequest
from eka.domain.value_objects import SourceType
from eka.evaluation import EvaluationSample, RagEvaluator
from eka.infrastructure.database.engine import Database
from tests.support.container import build_test_container

pytestmark = pytest.mark.integration

_CORPUS = (
    "The capital of France is Paris. Paris is a major European city.\n\n"
    "Python is a high-level programming language used for data science.\n\n"
    "Bananas are a yellow tropical fruit."
)


@pytest_asyncio.fixture
async def evaluator(database: Database) -> AsyncIterator[RagEvaluator]:
    settings = Settings(environment="test", log_json=False)
    container: Container = build_test_container(settings, database)
    await container.ingest_and_index(
        LoadRequest(source_type=SourceType.TEXT, data=_CORPUS.encode(), filename="kb.txt")
    )
    yield RagEvaluator(retriever=container.retriever, ask_use_case=container.ask_use_case)
    await container.shutdown()


async def test_evaluation_report_has_metrics_in_range(evaluator: RagEvaluator) -> None:
    samples = [
        EvaluationSample(
            question="What is the capital of France?",
            ground_truth_answer="Paris is the capital of France.",
            top_k=4,
            rerank_top_k=2,
        ),
        EvaluationSample(
            question="What programming language is used for data science?",
            ground_truth_answer="Python is a high-level programming language.",
            top_k=4,
            rerank_top_k=2,
        ),
    ]

    report = await evaluator.evaluate(samples)

    assert report.count == 2
    for metric in ("answer_relevancy", "faithfulness", "context_precision", "context_recall"):
        assert metric in report.aggregates
        assert 0.0 <= report.aggregates[metric] <= 1.0
    assert report.aggregates["latency_ms"] >= 0.0
    # The France answer should be faithful (grounded in retrieved context).
    france_case = next(c for c in report.cases if "France" in c.question)
    assert france_case.scores["faithfulness"] > 0.5
    assert france_case.contexts


async def test_evaluation_without_ground_truth_skips_reference_metrics(
    evaluator: RagEvaluator,
) -> None:
    report = await evaluator.evaluate([EvaluationSample(question="capital of France?")])
    case = report.cases[0]
    assert "answer_relevancy" in case.scores
    assert "faithfulness" in case.scores
    assert "context_precision" not in case.scores
