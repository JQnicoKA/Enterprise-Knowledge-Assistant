"""OpenAI chat-completions LLM adapter (optional ``openai`` extra)."""

from __future__ import annotations

from typing import Any

from eka.core.config import Settings
from eka.core.exceptions import ConfigurationError
from eka.domain.ports import LLM, LLMResponse
from eka.domain.value_objects import TokenUsage
from eka.infrastructure.llm.pricing import estimate_cost


class OpenAILLM(LLM):
    """Generates completions via the OpenAI Chat Completions API.

    The ``openai`` SDK is imported lazily so the package is only required when
    this provider is actually used. A pre-built ``client`` may be injected (used
    in tests) to avoid constructing a real client.
    """

    def __init__(
        self,
        *,
        model: str,
        api_key: str | None = None,
        base_url: str | None = None,
        temperature: float = 0.0,
        max_tokens: int = 1024,
        timeout: float = 60.0,
        client: Any | None = None,
    ) -> None:
        if client is None:
            try:
                from openai import AsyncOpenAI
            except ImportError as exc:  # pragma: no cover - exercised only without the extra
                raise ConfigurationError(
                    "openai is not installed. Install the 'openai' extra: "
                    'pip install -e ".[openai]"'
                ) from exc
            client = AsyncOpenAI(api_key=api_key, base_url=base_url, timeout=timeout)
        self._client = client
        self._model = model
        self._temperature = temperature
        self._max_tokens = max_tokens

    @classmethod
    def from_settings(cls, settings: Settings) -> OpenAILLM:
        key = settings.llm.openai_api_key
        if key is None:
            raise ConfigurationError("EKA_LLM__OPENAI_API_KEY is required for the OpenAI provider.")
        return cls(
            model=settings.llm.model,
            api_key=key.get_secret_value(),
            temperature=settings.llm.temperature,
            max_tokens=settings.llm.max_tokens,
            timeout=float(settings.llm.request_timeout_seconds),
        )

    async def generate(self, *, prompt: str, system: str | None = None) -> LLMResponse:
        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        response = await self._client.chat.completions.create(
            model=self._model,
            messages=messages,
            temperature=self._temperature,
            max_tokens=self._max_tokens,
        )

        text = response.choices[0].message.content or ""
        usage = None
        if response.usage is not None:
            usage = TokenUsage(
                prompt_tokens=response.usage.prompt_tokens,
                completion_tokens=response.usage.completion_tokens,
                cost_usd=estimate_cost(
                    response.model,
                    response.usage.prompt_tokens,
                    response.usage.completion_tokens,
                ),
            )
        return LLMResponse(text=text, model=response.model, usage=usage)


__all__ = ["OpenAILLM"]
