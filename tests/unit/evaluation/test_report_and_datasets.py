"""Unit tests for report rendering and dataset loading."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from eka.core.exceptions import ValidationError
from eka.evaluation.datasets import load_samples
from eka.evaluation.models import CaseResult, EvaluationReport
from eka.evaluation.report import to_html, to_json, to_markdown, write_reports


def _report() -> EvaluationReport:
    case = CaseResult(
        question="What is the capital of France?",
        answer="Paris [1].",
        contexts=["Paris is the capital of France."],
        sources=["doc://geo"],
        scores={"answer_relevancy": 0.8, "faithfulness": 1.0, "context_recall": 0.9},
        latency_ms=12.3,
        cost_usd=0.0001,
    )
    return EvaluationReport(cases=[case], aggregates={"faithfulness": 1.0, "latency_ms": 12.3})


@pytest.mark.unit
def test_to_json_roundtrips() -> None:
    data = json.loads(to_json(_report()))
    assert data["count"] == 1
    assert data["aggregates"]["faithfulness"] == 1.0
    assert data["cases"][0]["question"].startswith("What")


@pytest.mark.unit
def test_to_markdown_and_html_contain_metrics() -> None:
    report = _report()
    md = to_markdown(report)
    assert "# RAG Evaluation Report" in md
    assert "faithfulness" in md
    html = to_html(report)
    assert "<table" in html and "faithfulness" in html


@pytest.mark.unit
def test_write_reports_creates_files(tmp_path: Path) -> None:
    paths = write_reports(_report(), tmp_path / "out")
    assert paths["json"].exists()
    assert paths["markdown"].exists()
    assert paths["html"].exists()


@pytest.mark.unit
def test_load_samples(tmp_path: Path) -> None:
    dataset = tmp_path / "ds.json"
    dataset.write_text(
        json.dumps(
            [
                {"question": "q1", "ground_truth_answer": "a1", "top_k": 3},
                {"question": "q2"},
            ]
        ),
        encoding="utf-8",
    )
    samples = load_samples(dataset)
    assert [s.question for s in samples] == ["q1", "q2"]
    assert samples[0].ground_truth_answer == "a1"
    assert samples[0].top_k == 3


@pytest.mark.unit
def test_load_samples_rejects_bad_shapes(tmp_path: Path) -> None:
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"not": "a list"}), encoding="utf-8")
    with pytest.raises(ValidationError):
        load_samples(bad)

    missing_q = tmp_path / "mq.json"
    missing_q.write_text(json.dumps([{"answer": "x"}]), encoding="utf-8")
    with pytest.raises(ValidationError):
        load_samples(missing_q)
