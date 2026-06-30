"""Unit tests for the LLM factory."""

from __future__ import annotations

import pytest

from eka.core.config import Settings
from eka.core.exceptions import ConfigurationError
from eka.infrastructure.llm import ExtractiveLLM, OllamaLLM, create_llm


def _settings(**llm: object) -> Settings:
    return Settings(llm=llm)  # type: ignore[arg-type]


@pytest.mark.unit
def test_factory_defaults_to_extractive() -> None:
    assert isinstance(create_llm(_settings(provider="extractive")), ExtractiveLLM)


@pytest.mark.unit
def test_factory_builds_ollama() -> None:
    assert isinstance(create_llm(_settings(provider="ollama", model="llama3")), OllamaLLM)


@pytest.mark.unit
def test_factory_requires_keys_for_cloud_providers() -> None:
    with pytest.raises(ConfigurationError):
        create_llm(_settings(provider="openai", model="gpt-4o-mini"))
    with pytest.raises(ConfigurationError):
        create_llm(_settings(provider="anthropic", model="claude-opus-4-8"))
