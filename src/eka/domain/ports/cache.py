"""Port: key/value cache."""

from __future__ import annotations

from abc import ABC, abstractmethod


class Cache(ABC):
    """A simple string key/value cache with optional per-key expiry.

    Used to memoise expensive results (embeddings, answers, ...). Redis-backed
    and in-memory implementations live in the infrastructure layer.
    """

    @abstractmethod
    async def get(self, key: str) -> str | None:
        """Return the cached value for ``key`` or ``None`` if absent/expired."""

    @abstractmethod
    async def set(self, key: str, value: str, *, ttl: int | None = None) -> None:
        """Store ``value`` under ``key`` with an optional time-to-live (seconds)."""

    @abstractmethod
    async def delete(self, key: str) -> None:
        """Remove ``key`` from the cache (no-op if absent)."""

    @abstractmethod
    async def ping(self) -> bool:
        """Return ``True`` if the cache backend is reachable."""


__all__ = ["Cache"]
