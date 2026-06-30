"""Application-layer data transfer objects.

DTOs decouple the delivery layer (HTTP) from the domain. They are plain,
framework-free dataclasses; the API layer maps Pydantic request models to these
and domain results back to Pydantic responses.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class AskQuestionInput:
    """Input for the *ask a question* use case."""

    question: str
    top_k: int = 5
    rerank_top_k: int | None = None
    filters: Mapping[str, str] = field(default_factory=dict)


__all__ = ["AskQuestionInput"]
