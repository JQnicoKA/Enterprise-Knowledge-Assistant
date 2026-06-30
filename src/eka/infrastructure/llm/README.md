# LLM providers

Implementations of the `LLM` port. Select one via `EKA_LLM__PROVIDER`.

| Provider | Class | Dependency | Notes |
|----------|-------|-----------|-------|
| `extractive` | `ExtractiveLLM` | none (stdlib) | **Offline default.** Returns the top context passage cited as `[1]`. No key, no network — runs the full RAG pipeline locally and in CI. |
| `openai` | `OpenAILLM` | `openai` extra | Chat Completions API. Lazy SDK import. |
| `anthropic` | `AnthropicLLM` | `anthropic` extra | Claude Messages API (default `claude-opus-4-8`). No `temperature` (rejected on Opus 4.x); handles `stop_reason == "refusal"`. |
| `ollama` | `OllamaLLM` | `httpx` (core) | Local models via `/api/chat`. |

```bash
pip install -e ".[openai]"      # or ".[anthropic]"
```

`create_llm(settings)` builds the configured provider. All return an
`LLMResponse` with text, model and `TokenUsage` (token counts + estimated
`cost_usd` from `pricing.py`).

## Testability

Cloud adapters accept an injected `client`, so the request/response mapping is
unit-tested **offline** with stub clients — no SDK or key required. The Ollama
adapter is tested with an `httpx.MockTransport`.

## Citations & caching

The `AskQuestionUseCase` flags hallucinated citation markers (a `[n]` with no
matching source) for observability, and can cache full answers through the
`Cache` port (key = hash of question + retrieval params), serialised via
`eka.application.serialization`.
