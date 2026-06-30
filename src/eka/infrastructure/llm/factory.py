"""LLM factory: build the configured provider from settings."""

from __future__ import annotations

from eka.core.config import Settings
from eka.domain.ports import LLM
from eka.infrastructure.llm.anthropic_llm import AnthropicLLM
from eka.infrastructure.llm.extractive_llm import ExtractiveLLM
from eka.infrastructure.llm.ollama_llm import OllamaLLM
from eka.infrastructure.llm.openai_llm import OpenAILLM


def create_llm(settings: Settings) -> LLM:
    """Instantiate the LLM provider named by ``settings.llm.provider``."""
    provider = settings.llm.provider
    if provider == "openai":
        return OpenAILLM.from_settings(settings)
    if provider == "anthropic":
        return AnthropicLLM.from_settings(settings)
    if provider == "ollama":
        return OllamaLLM.from_settings(settings)
    return ExtractiveLLM()


__all__ = ["create_llm"]
