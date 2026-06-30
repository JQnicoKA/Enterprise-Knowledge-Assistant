"""Port: document loading from a source."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    # Imported only for typing to avoid a runtime import cycle between the
    # ``ports`` and ``ingestion`` packages.
    from eka.domain.ingestion.models import LoadRequest, RawDocument
    from eka.domain.value_objects import SourceType


class DocumentLoader(ABC):
    """Extracts raw text (and metadata) from a source.

    A single source may yield several documents (e.g. one per file in a GitHub
    repository, one per page of a crawled site). Concrete loaders live in the
    infrastructure layer; a registry composes them behind this same interface.
    """

    @abstractmethod
    def supports(self, source_type: SourceType) -> bool:
        """Whether this loader can handle the given source type."""

    @abstractmethod
    async def load(self, request: LoadRequest) -> list[RawDocument]:
        """Load and return one or more raw documents from the request."""


__all__ = ["DocumentLoader"]
