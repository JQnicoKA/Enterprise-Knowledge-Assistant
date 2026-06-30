"""Unit tests for the in-memory cache."""

from __future__ import annotations

import pytest

from eka.infrastructure.cache import InMemoryCache


@pytest.mark.unit
async def test_set_get_delete() -> None:
    cache = InMemoryCache()
    assert await cache.get("missing") is None

    await cache.set("k", "v")
    assert await cache.get("k") == "v"

    await cache.delete("k")
    assert await cache.get("k") is None


@pytest.mark.unit
async def test_ttl_expiry(monkeypatch: pytest.MonkeyPatch) -> None:
    cache = InMemoryCache()
    clock = {"now": 1000.0}
    monkeypatch.setattr(
        "eka.infrastructure.cache.memory_cache.time.monotonic", lambda: clock["now"]
    )

    await cache.set("k", "v", ttl=10)
    assert await cache.get("k") == "v"

    clock["now"] = 1011.0  # advance beyond TTL
    assert await cache.get("k") is None


@pytest.mark.unit
async def test_ping_and_clear() -> None:
    cache = InMemoryCache()
    await cache.set("k", "v")
    cache.clear()
    assert await cache.get("k") is None
    assert await cache.ping() is True
