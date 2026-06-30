"""Ollama LLM adapter (local models via HTTP)."""

from __future__ import annotations

from typing import Any

import httpx

from eka.core.config import Settings
from eka.domain.ports import LLM, LLMResponse
from eka.domain.value_objects import TokenUsage


class OllamaLLM(LLM):
    """Generates completions via a local Ollama server's ``/api/chat`` endpoint."""

    def __init__(
        self,
        *,
        model: str,
        base_url: str = "http://localhost:11434",
        temperature: float = 0.0,
        timeout: float = 60.0,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._model = model
        self._base_url = base_url.rstrip("/")
        self._temperature = temperature
        self._timeout = timeout
        self._client = client

    @classmethod
    def from_settings(cls, settings: Settings) -> OllamaLLM:
        return cls(
            model=settings.llm.model,
            base_url=settings.llm.ollama_base_url,
            temperature=settings.llm.temperature,
            timeout=float(settings.llm.request_timeout_seconds),
        )

    async def generate(self, *, prompt: str, system: str | None = None) -> LLMResponse:
        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self._model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": self._temperature},
        }

        if self._client is not None:
            data = await self._post(self._client, payload)
        else:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                data = await self._post(client, payload)

        text = data.get("message", {}).get("content", "")
        usage = TokenUsage(
            prompt_tokens=int(data.get("prompt_eval_count", 0)),
            completion_tokens=int(data.get("eval_count", 0)),
        )
        return LLMResponse(text=text, model=data.get("model", self._model), usage=usage)

    async def _post(self, client: httpx.AsyncClient, payload: dict[str, Any]) -> dict[str, Any]:
        response = await client.post(f"{self._base_url}/api/chat", json=payload)
        response.raise_for_status()
        result: dict[str, Any] = response.json()
        return result


__all__ = ["OllamaLLM"]
