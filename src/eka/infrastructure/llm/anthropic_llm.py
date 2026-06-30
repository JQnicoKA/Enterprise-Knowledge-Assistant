"""Anthropic (Claude) LLM adapter (optional ``anthropic`` extra).

Uses the official ``anthropic`` SDK Messages API. Defaults to the most capable
Claude model. Note the Opus 4.x request surface: ``temperature`` is not sent
(rejected on Opus 4.7+), and a ``stop_reason == "refusal"`` is handled explicitly.
"""

from __future__ import annotations

from typing import Any

from eka.application.prompts import NO_CONTEXT_ANSWER
from eka.core.config import Settings
from eka.core.exceptions import ConfigurationError
from eka.domain.ports import LLM, LLMResponse
from eka.domain.value_objects import TokenUsage
from eka.infrastructure.llm.pricing import estimate_cost

DEFAULT_MODEL = "claude-opus-4-8"


class AnthropicLLM(LLM):
    """Generates completions via the Anthropic Messages API."""

    def __init__(
        self,
        *,
        model: str = DEFAULT_MODEL,
        api_key: str | None = None,
        max_tokens: int = 1024,
        timeout: float = 60.0,
        client: Any | None = None,
    ) -> None:
        if client is None:
            try:
                from anthropic import AsyncAnthropic
            except ImportError as exc:  # pragma: no cover - exercised only without the extra
                raise ConfigurationError(
                    "anthropic is not installed. Install the 'anthropic' extra: "
                    'pip install -e ".[anthropic]"'
                ) from exc
            client = AsyncAnthropic(api_key=api_key, timeout=timeout)
        self._client = client
        self._model = model
        self._max_tokens = max_tokens

    @classmethod
    def from_settings(cls, settings: Settings) -> AnthropicLLM:
        key = settings.llm.anthropic_api_key
        if key is None:
            raise ConfigurationError(
                "EKA_LLM__ANTHROPIC_API_KEY is required for the Anthropic provider."
            )
        model = settings.llm.model if settings.llm.model.startswith("claude") else DEFAULT_MODEL
        return cls(
            model=model,
            api_key=key.get_secret_value(),
            max_tokens=settings.llm.max_tokens,
            timeout=float(settings.llm.request_timeout_seconds),
        )

    async def generate(self, *, prompt: str, system: str | None = None) -> LLMResponse:
        kwargs: dict[str, Any] = {
            "model": self._model,
            "max_tokens": self._max_tokens,
            "messages": [{"role": "user", "content": prompt}],
        }
        if system:
            kwargs["system"] = system

        message = await self._client.messages.create(**kwargs)

        if getattr(message, "stop_reason", None) == "refusal":
            text = NO_CONTEXT_ANSWER
        else:
            text = next(
                (block.text for block in message.content if getattr(block, "type", None) == "text"),
                "",
            )

        usage = None
        if getattr(message, "usage", None) is not None:
            usage = TokenUsage(
                prompt_tokens=message.usage.input_tokens,
                completion_tokens=message.usage.output_tokens,
                cost_usd=estimate_cost(
                    message.model, message.usage.input_tokens, message.usage.output_tokens
                ),
            )
        return LLMResponse(text=text, model=message.model, usage=usage)


__all__ = ["AnthropicLLM"]
