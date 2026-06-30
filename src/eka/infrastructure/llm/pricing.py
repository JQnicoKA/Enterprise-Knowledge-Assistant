"""Approximate LLM pricing for cost estimation.

Prices are USD per 1M tokens ``(input, output)``. They are best-effort and may
drift; treat estimated costs as indicative, not billing-accurate.
"""

from __future__ import annotations

_PRICES: dict[str, tuple[float, float]] = {
    # Anthropic (per the Claude API reference).
    "claude-opus-4-8": (5.0, 25.0),
    "claude-opus-4-7": (5.0, 25.0),
    "claude-opus-4-6": (5.0, 25.0),
    "claude-sonnet-4-6": (3.0, 15.0),
    "claude-haiku-4-5": (1.0, 5.0),
    "claude-fable-5": (10.0, 50.0),
    # OpenAI (approximate).
    "gpt-4o": (2.5, 10.0),
    "gpt-4o-mini": (0.15, 0.6),
    "gpt-4.1": (2.0, 8.0),
    "gpt-4.1-mini": (0.4, 1.6),
    "gpt-4.1-nano": (0.1, 0.4),
}


def estimate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float | None:
    """Estimate the USD cost of a call, or ``None`` if the model is unknown."""
    price = _lookup(model)
    if price is None:
        return None
    cost = prompt_tokens / 1_000_000 * price[0] + completion_tokens / 1_000_000 * price[1]
    return round(cost, 6)


def _lookup(model: str) -> tuple[float, float] | None:
    if model in _PRICES:
        return _PRICES[model]
    # Tolerate dated/suffixed ids (e.g. "gpt-4o-mini-2024-07-18"); the longest
    # matching prefix wins so "gpt-4o-mini-*" doesn't match "gpt-4o" first.
    for key in sorted(_PRICES, key=len, reverse=True):
        if model.startswith(key):
            return _PRICES[key]
    return None


__all__ = ["estimate_cost"]
