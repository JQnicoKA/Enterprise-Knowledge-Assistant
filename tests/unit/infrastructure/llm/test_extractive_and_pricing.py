"""Unit tests for the offline ExtractiveLLM and the pricing helper."""

from __future__ import annotations

import pytest

from eka.application.prompts import NO_CONTEXT_ANSWER, RAG_SYSTEM_PROMPT, build_user_prompt
from eka.infrastructure.llm import ExtractiveLLM
from eka.infrastructure.llm.pricing import estimate_cost


@pytest.mark.unit
async def test_extractive_llm_returns_cited_passage() -> None:
    context = "[1] (source: doc://a)\nParis is the capital of France. It is in Europe."
    prompt = build_user_prompt(context=context, question="capital of France?")

    response = await ExtractiveLLM().generate(prompt=prompt, system=RAG_SYSTEM_PROMPT)

    assert response.model == "extractive"
    assert "Paris is the capital of France" in response.text
    assert response.text.endswith("[1]")
    assert response.usage is not None


@pytest.mark.unit
async def test_extractive_llm_without_context() -> None:
    response = await ExtractiveLLM().generate(prompt="no context here", system=None)
    assert response.text == NO_CONTEXT_ANSWER


@pytest.mark.unit
def test_estimate_cost_known_models() -> None:
    # 1M prompt + 1M completion tokens at opus-4-8 rates ($5 / $25).
    assert estimate_cost("claude-opus-4-8", 1_000_000, 1_000_000) == pytest.approx(30.0)
    assert estimate_cost("gpt-4o-mini", 1_000_000, 0) == pytest.approx(0.15)


@pytest.mark.unit
def test_estimate_cost_prefix_and_unknown() -> None:
    # Dated suffix should still match by prefix.
    assert estimate_cost("gpt-4o-mini-2024-07-18", 1_000_000, 0) == pytest.approx(0.15)
    assert estimate_cost("some-unknown-model", 100, 100) is None
