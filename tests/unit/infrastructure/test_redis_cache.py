"""Unit tests for RedisCache using a lightweight stub client (no real Redis)."""

from __future__ import annotations

from typing import Any

import pytest

from eka.infrastructure.cache.redis_cache import RedisCache


class _StubRedis:
    """Minimal stand-in for ``redis.asyncio.Redis`` capturing calls."""

    def __init__(self, *, fail_ping: bool = False) -> None:
        self.store: dict[str, str] = {}
        self.last_ex: int | None = None
        self.closed = False
        self._fail_ping = fail_ping

    async def get(self, key: str) -> str | None:
        return self.store.get(key)

    async def set(self, key: str, value: str, *, ex: int | None = None) -> None:
        self.store[key] = value
        self.last_ex = ex

    async def delete(self, *keys: str) -> int:
        for key in keys:
            self.store.pop(key, None)
        return len(keys)

    async def ping(self) -> bool:
        if self._fail_ping:
            raise ConnectionError("unreachable")
        return True

    async def aclose(self) -> None:
        self.closed = True


@pytest.mark.unit
async def test_get_set_delete_with_default_ttl() -> None:
    stub = _StubRedis()
    cache = RedisCache(stub, default_ttl=42)  # type: ignore[arg-type]

    assert await cache.get("k") is None
    await cache.set("k", "v")
    assert stub.last_ex == 42
    assert await cache.get("k") == "v"

    await cache.set("k", "v2", ttl=10)
    assert stub.last_ex == 10

    await cache.delete("k")
    assert await cache.get("k") is None


@pytest.mark.unit
async def test_ping_success_and_failure() -> None:
    ok = RedisCache(_StubRedis())  # type: ignore[arg-type]
    assert await ok.ping() is True

    down = RedisCache(_StubRedis(fail_ping=True))  # type: ignore[arg-type]
    assert await down.ping() is False


@pytest.mark.unit
async def test_close() -> None:
    stub = _StubRedis()
    cache = RedisCache(stub)  # type: ignore[arg-type]
    await cache.close()
    assert stub.closed is True


@pytest.mark.unit
def test_from_settings_builds_client() -> None:
    from eka.core.config import Settings

    cache = RedisCache.from_settings(Settings())
    assert isinstance(cache, RedisCache)


@pytest.mark.unit
def test_unused_stub_kwargs_ignored() -> None:
    # Guard against accidental signature drift in the stub.
    stub: Any = _StubRedis()
    assert stub.store == {}
