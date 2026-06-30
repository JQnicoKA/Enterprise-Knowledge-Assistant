"""In-memory cache: a process-local fallback and a test double."""

from __future__ import annotations

import time

from eka.domain.ports import Cache


class InMemoryCache(Cache):
    """A simple dict-backed cache honouring per-key TTLs.

    Suitable for tests and single-process local development. Not shared across
    processes -- use :class:`~eka.infrastructure.cache.redis_cache.RedisCache`
    in production.
    """

    def __init__(self) -> None:
        # key -> (value, expiry_epoch_or_None)
        self._store: dict[str, tuple[str, float | None]] = {}

    async def get(self, key: str) -> str | None:
        entry = self._store.get(key)
        if entry is None:
            return None
        value, expiry = entry
        if expiry is not None and expiry < time.monotonic():
            del self._store[key]
            return None
        return value

    async def set(self, key: str, value: str, *, ttl: int | None = None) -> None:
        expiry = time.monotonic() + ttl if ttl else None
        self._store[key] = (value, expiry)

    async def delete(self, key: str) -> None:
        self._store.pop(key, None)

    async def ping(self) -> bool:
        return True

    def clear(self) -> None:
        """Empty the cache (test helper)."""
        self._store.clear()


__all__ = ["InMemoryCache"]
