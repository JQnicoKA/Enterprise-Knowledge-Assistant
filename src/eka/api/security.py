"""API security primitives: API-key verification and rate limiting."""

from __future__ import annotations

import time
from collections import defaultdict, deque

API_KEY_HEADER = "X-API-Key"


def verify_api_key(provided: str | None, allowed: list[str]) -> bool:
    """Return whether the request is authorised.

    With no configured keys, authentication is disabled (open access).
    """
    if not allowed:
        return True
    return provided is not None and provided in allowed


class RateLimiter:
    """In-process sliding-window rate limiter (per key, per minute).

    Sufficient for a single instance; a multi-instance deployment would back this
    with Redis. Disabled when ``per_minute`` is 0.
    """

    _WINDOW_SECONDS = 60.0

    def __init__(self, per_minute: int) -> None:
        self._limit = per_minute
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    @property
    def enabled(self) -> bool:
        """Whether rate limiting is active."""
        return self._limit > 0

    def allow(self, key: str, *, now: float | None = None) -> bool:
        """Record a hit for ``key`` and return whether it is within the limit."""
        if not self.enabled:
            return True
        current = now if now is not None else time.monotonic()
        bucket = self._hits[key]
        cutoff = current - self._WINDOW_SECONDS
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        if len(bucket) >= self._limit:
            return False
        bucket.append(current)
        return True


__all__ = ["API_KEY_HEADER", "RateLimiter", "verify_api_key"]
