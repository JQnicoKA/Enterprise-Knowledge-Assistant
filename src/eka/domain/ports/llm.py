"""Port: large language model text generation."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from eka.domain.value_objects import TokenUsage


@dataclass(frozen=True, slots=True)
class LLMResponse:
    """The result of a single LLM generation call."""

    text: str
    model: str
    usage: TokenUsage | None = None


class LLM(ABC):
    """Generates text completions from a prompt.

    Concrete providers (OpenAI, Ollama) are introduced in step 7.
    """

    @abstractmethod
    async def generate(self, *, prompt: str, system: str | None = None) -> LLMResponse:
        """Produce a completion for ``prompt`` under an optional ``system`` instruction."""


__all__ = ["LLM", "LLMResponse"]
