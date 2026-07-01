"""Unit tests for the heuristic evaluation metrics."""

from __future__ import annotations

import pytest

from eka.evaluation.metrics import (
    answer_relevancy,
    context_precision,
    context_recall,
    faithfulness,
)


@pytest.mark.unit
def test_answer_relevancy_rewards_on_topic_answers() -> None:
    on_topic = answer_relevancy("What is the capital of France?", "The capital of France is Paris.")
    off_topic = answer_relevancy("What is the capital of France?", "Bananas are yellow fruit.")
    assert on_topic > off_topic
    assert 0.0 <= off_topic <= on_topic <= 1.0


@pytest.mark.unit
def test_faithfulness_high_when_answer_in_context() -> None:
    contexts = ["Paris is the capital of France and a major European city."]
    grounded = faithfulness("Paris is the capital of France.", contexts)
    hallucinated = faithfulness("Tokyo is the capital of Japan.", contexts)
    assert grounded > hallucinated
    assert grounded == pytest.approx(1.0)


@pytest.mark.unit
def test_faithfulness_empty_answer_or_context() -> None:
    assert faithfulness("", ["ctx"]) == 0.0
    assert faithfulness("answer", []) == 0.0


@pytest.mark.unit
def test_context_precision() -> None:
    contexts = ["Paris is the capital of France.", "Bananas are yellow."]
    precision = context_precision(contexts, "Paris is the capital of France.")
    assert precision == pytest.approx(0.5)  # one of two contexts is relevant
    assert context_precision([], "x") == 0.0


@pytest.mark.unit
def test_context_recall() -> None:
    contexts = ["Paris is the capital of France."]
    full = context_recall(contexts, "Paris capital France")
    partial = context_recall(contexts, "Paris Tokyo Berlin Madrid")
    assert full == pytest.approx(1.0)
    assert 0.0 < partial < 1.0
