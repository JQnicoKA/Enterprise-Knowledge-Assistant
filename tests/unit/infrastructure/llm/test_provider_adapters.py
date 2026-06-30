"""Unit tests for OpenAI / Anthropic / Ollama adapters using stub clients.

No provider SDK is installed; each adapter accepts an injected client, so these
tests fully exercise the request/response mapping offline.
"""

from __future__ import annotations

from typing import ClassVar

import httpx
import pytest

from eka.infrastructure.llm import AnthropicLLM, OllamaLLM, OpenAILLM


# --- OpenAI ---------------------------------------------------------------
class _OpenAIUsage:
    prompt_tokens = 12
    completion_tokens = 8


class _OpenAIMessage:
    content = "Paris [1]."


class _OpenAIChoice:
    message = _OpenAIMessage()


class _OpenAIResponse:
    choices: ClassVar = [_OpenAIChoice()]
    model = "gpt-4o-mini"
    usage = _OpenAIUsage()


class _OpenAICompletions:
    def __init__(self) -> None:
        self.kwargs: dict[str, object] = {}

    async def create(self, **kwargs: object) -> _OpenAIResponse:
        self.kwargs = kwargs
        return _OpenAIResponse()


class _OpenAIChat:
    def __init__(self) -> None:
        self.completions = _OpenAICompletions()


class _OpenAIClient:
    def __init__(self) -> None:
        self.chat = _OpenAIChat()


@pytest.mark.unit
async def test_openai_adapter_maps_response_and_cost() -> None:
    client = _OpenAIClient()
    llm = OpenAILLM(model="gpt-4o-mini", client=client, temperature=0.0, max_tokens=256)

    response = await llm.generate(prompt="capital of France?", system="be helpful")

    assert response.text == "Paris [1]."
    assert response.model == "gpt-4o-mini"
    assert response.usage is not None
    assert response.usage.total_tokens == 20
    assert response.usage.cost_usd is not None
    # System + user messages were sent.
    messages = client.chat.completions.kwargs["messages"]
    assert messages[0] == {"role": "system", "content": "be helpful"}
    assert messages[1]["role"] == "user"


# --- Anthropic ------------------------------------------------------------
class _AnthropicUsage:
    input_tokens = 30
    output_tokens = 10


class _AnthropicBlock:
    type = "text"
    text = "Paris is the capital [1]."


class _AnthropicMessage:
    content: ClassVar = [_AnthropicBlock()]
    model = "claude-opus-4-8"
    stop_reason = "end_turn"
    usage = _AnthropicUsage()


class _AnthropicMessages:
    def __init__(self) -> None:
        self.kwargs: dict[str, object] = {}

    async def create(self, **kwargs: object) -> _AnthropicMessage:
        self.kwargs = kwargs
        return _AnthropicMessage()


class _AnthropicClient:
    def __init__(self) -> None:
        self.messages = _AnthropicMessages()


class _RefusalMessage(_AnthropicMessage):
    stop_reason = "refusal"
    content: ClassVar[list[_AnthropicBlock]] = []


class _RefusalMessages(_AnthropicMessages):
    async def create(self, **kwargs: object) -> _AnthropicMessage:
        return _RefusalMessage()


class _RefusalClient:
    def __init__(self) -> None:
        self.messages = _RefusalMessages()


@pytest.mark.unit
async def test_anthropic_adapter_maps_response_without_temperature() -> None:
    client = _AnthropicClient()
    llm = AnthropicLLM(model="claude-opus-4-8", client=client, max_tokens=512)

    response = await llm.generate(prompt="capital of France?", system="ground answers")

    assert response.text == "Paris is the capital [1]."
    assert response.model == "claude-opus-4-8"
    assert response.usage is not None and response.usage.total_tokens == 40
    # Opus 4.x rejects temperature — it must not be sent.
    assert "temperature" not in client.messages.kwargs
    assert client.messages.kwargs["system"] == "ground answers"


@pytest.mark.unit
async def test_anthropic_adapter_handles_refusal() -> None:
    llm = AnthropicLLM(model="claude-opus-4-8", client=_RefusalClient())
    response = await llm.generate(prompt="q", system=None)
    assert "don't have enough information" in response.text


# --- Ollama ---------------------------------------------------------------
@pytest.mark.unit
async def test_ollama_adapter_maps_chat_response() -> None:
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        return httpx.Response(
            200,
            json={
                "model": "llama3",
                "message": {"content": "Paris [1]."},
                "prompt_eval_count": 15,
                "eval_count": 4,
            },
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    llm = OllamaLLM(model="llama3", client=client)

    response = await llm.generate(prompt="capital of France?", system="sys")
    await client.aclose()

    assert response.text == "Paris [1]."
    assert response.model == "llama3"
    assert response.usage is not None and response.usage.total_tokens == 19
    assert captured["url"].endswith("/api/chat")
