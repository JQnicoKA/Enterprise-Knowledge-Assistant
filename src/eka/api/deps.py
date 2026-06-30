"""FastAPI dependencies (composition-root wiring).

Dependencies resolve shared resources from ``app.state``, populated by
:func:`eka.api.app.create_app`. Reading from ``app.state`` (rather than globals)
honours the exact :class:`Settings`/:class:`Container` passed to the factory --
essential for tests and multi-config setups.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from fastapi import Request

from eka.api.security import API_KEY_HEADER, verify_api_key
from eka.core.config import Settings
from eka.core.exceptions import AuthenticationError, RateLimitExceededError

if TYPE_CHECKING:
    from eka.api.container import Container


def get_settings(request: Request) -> Settings:
    """Return the :class:`Settings` bound to the running application."""
    settings: Settings = request.app.state.settings
    return settings


def get_container(request: Request) -> Container:
    """Return the :class:`Container` bound to the running application."""
    container: Container = request.app.state.container
    return container


def require_api_key(request: Request) -> None:
    """Reject the request when API-key auth is enabled and the key is invalid."""
    container = get_container(request)
    allowed = container.settings.security.api_keys
    provided = request.headers.get(API_KEY_HEADER)
    if not verify_api_key(provided, allowed):
        raise AuthenticationError("Missing or invalid API key.")


def rate_limit(request: Request) -> None:
    """Enforce the configured per-minute rate limit, keyed by API key or client."""
    container = get_container(request)
    limiter = container.rate_limiter
    if not limiter.enabled:
        return
    key = request.headers.get(API_KEY_HEADER) or (
        request.client.host if request.client else "anonymous"
    )
    if not limiter.allow(key):
        raise RateLimitExceededError("Rate limit exceeded. Slow down.")


__all__ = ["get_container", "get_settings", "rate_limit", "require_api_key"]
