"""Domain-specific exceptions.

These build on the cross-cutting :mod:`eka.core.exceptions` hierarchy so the API
layer can translate them with the same envelope, while giving the domain stable,
expressive error codes.
"""

from __future__ import annotations

from eka.core.exceptions import ConflictError, NotFoundError, ValidationError


class EmptyContentError(ValidationError):
    """Raised when content required for a domain object is missing."""

    code = "empty_content"


class InvalidStateTransitionError(ConflictError):
    """Raised when a document is moved to an illegal lifecycle state."""

    code = "invalid_state_transition"


class DocumentNotFoundError(NotFoundError):
    """Raised when a requested document does not exist."""

    code = "document_not_found"


__all__ = [
    "DocumentNotFoundError",
    "EmptyContentError",
    "InvalidStateTransitionError",
]
