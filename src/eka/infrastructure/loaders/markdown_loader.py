"""Loader for Markdown and plain-text files."""

from __future__ import annotations

from eka.core.exceptions import ValidationError
from eka.domain.ingestion.models import LoadRequest, RawDocument
from eka.domain.ports import DocumentLoader
from eka.domain.value_objects import DocumentMetadata, SourceType
from eka.infrastructure.loaders.base import title_from_filename, title_from_markdown

_SUPPORTED = frozenset({SourceType.MARKDOWN, SourceType.TEXT})


class MarkdownLoader(DocumentLoader):
    """Decodes Markdown/plain-text bytes into a single raw document."""

    def supports(self, source_type: SourceType) -> bool:
        return source_type in _SUPPORTED

    async def load(self, request: LoadRequest) -> list[RawDocument]:
        if request.data is None:
            raise ValidationError("Markdown/text ingestion requires file 'data'.")

        text = request.data.decode("utf-8", errors="replace")
        title = (
            title_from_markdown(text) if request.source_type == SourceType.MARKDOWN else None
        ) or title_from_filename(request.filename)
        source = request.uri or request.filename or "text"

        metadata = DocumentMetadata(
            source=source,
            title=title,
            extra=dict(request.extra),
        )
        return [RawDocument(content=text, source_type=request.source_type, metadata=metadata)]


__all__ = ["MarkdownLoader"]
