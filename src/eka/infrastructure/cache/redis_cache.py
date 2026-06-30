"""Redis-backed cache implementation."""

from __future__ import annotations

from redis.asyncio import Redis

from eka.core.config import Settings
from eka.core.logging import get_logger
from eka.domain.ports import Cache

_logger = get_logger("eka.cache.redis")


class RedisCache(Cache):
    """A :class:`Cache` backed by Redis (``redis.asyncio``)."""

    def __init__(self, client: Redis, *, default_ttl: int | None = None) -> None:
        self._client = client
        self._default_ttl = default_ttl

    @classmethod
    def from_settings(cls, settings: Settings) -> RedisCache:
        """Build a :class:`RedisCache` from application settings."""
        client: Redis = Redis.from_url(settings.redis.dsn, decode_responses=True)
        ttl = settings.redis.ttl_seconds or None
        return cls(client, default_ttl=ttl)

    async def get(self, key: str) -> str | None:
        value = await self._client.get(key)
        return value if value is None else str(value)

    async def set(self, key: str, value: str, *, ttl: int | None = None) -> None:
        await self._client.set(key, value, ex=ttl if ttl is not None else self._default_ttl)

    async def delete(self, key: str) -> None:
        await self._client.delete(key)

    async def ping(self) -> bool:
        try:
            return bool(await self._client.ping())
        except Exception as exc:
            _logger.warning("redis_ping_failed", error=str(exc))
            return False

    async def close(self) -> None:
        """Close the underlying Redis connection."""
        await self._client.aclose()


__all__ = ["RedisCache"]
