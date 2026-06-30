"""Loader registry: a composite that dispatches by source type."""

from __future__ import annotations

from collections.abc import Sequence

from eka.core.exceptions import ValidationError
from eka.domain.ingestion.models import LoadRequest, RawDocument
from eka.domain.ports import DocumentLoader
from eka.domain.value_objects import SourceType
from eka.infrastructure.loaders.docx_loader import DocxLoader
from eka.infrastructure.loaders.github_loader import GithubLoader
from eka.infrastructure.loaders.http import HttpClient
from eka.infrastructure.loaders.markdown_loader import MarkdownLoader
from eka.infrastructure.loaders.pdf_loader import PdfLoader
from eka.infrastructure.loaders.web_loader import WebLoader


class LoaderRegistry(DocumentLoader):
    """Delegates loading to the first registered loader that supports the type.

    Implementing :class:`DocumentLoader` itself (the Composite pattern) lets the
    ingestion use case depend on a single port regardless of how many concrete
    loaders exist.
    """

    def __init__(self, loaders: Sequence[DocumentLoader]) -> None:
        self._loaders = list(loaders)

    def supports(self, source_type: SourceType) -> bool:
        return any(loader.supports(source_type) for loader in self._loaders)

    async def load(self, request: LoadRequest) -> list[RawDocument]:
        for loader in self._loaders:
            if loader.supports(request.source_type):
                return await loader.load(request)
        raise ValidationError(f"No loader registered for source type {request.source_type}.")

    @classmethod
    def default(cls, *, http_client: HttpClient | None = None) -> LoaderRegistry:
        """Build a registry with all built-in loaders."""
        return cls(
            [
                PdfLoader(),
                DocxLoader(),
                MarkdownLoader(),
                WebLoader(http_client),
                GithubLoader(http_client),
            ]
        )


__all__ = ["LoaderRegistry"]
