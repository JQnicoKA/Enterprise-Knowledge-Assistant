"""Domain-level exception hierarchy.

All application errors derive from :class:`EKAError`. Carrying a stable
``code`` and an optional ``details`` mapping lets the API layer translate any
domain error into a consistent JSON payload without leaking internals.
"""

from __future__ import annotations

from typing import Any


class EKAError(Exception):
    """Base class for every Enterprise Knowledge Assistant error.

    Attributes:
        message: Human-readable description.
        code: Stable machine-readable identifier (used by the API layer).
        details: Optional structured context attached to the error.
    """

    code: str = "internal_error"
    http_status: int = 500

    def __init__(
        self,
        message: str,
        *,
        code: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        if code is not None:
            self.code = code
        self.details: dict[str, Any] = details or {}

    def __str__(self) -> str:  # pragma: no cover - trivial
        return self.message


class ConfigurationError(EKAError):
    """Raised when the application is misconfigured."""

    code = "configuration_error"
    http_status = 500


class ValidationError(EKAError):
    """Raised when input fails domain validation rules."""

    code = "validation_error"
    http_status = 422


class NotFoundError(EKAError):
    """Raised when a requested resource does not exist."""

    code = "not_found"
    http_status = 404


class ConflictError(EKAError):
    """Raised when an operation conflicts with current state."""

    code = "conflict"
    http_status = 409


class ExternalServiceError(EKAError):
    """Raised when a downstream dependency fails (DB, vector store, LLM...)."""

    code = "external_service_error"
    http_status = 502


class AuthenticationError(EKAError):
    """Raised when a request is missing or presents an invalid API key."""

    code = "unauthorized"
    http_status = 401


class RateLimitExceededError(EKAError):
    """Raised when a client exceeds its allowed request rate."""

    code = "rate_limited"
    http_status = 429


__all__ = [
    "AuthenticationError",
    "ConfigurationError",
    "ConflictError",
    "EKAError",
    "ExternalServiceError",
    "NotFoundError",
    "RateLimitExceededError",
    "ValidationError",
]
