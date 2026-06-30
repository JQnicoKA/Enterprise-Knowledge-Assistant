"""Loader for web pages (fetch + HTML-to-text)."""

from __future__ import annotations

from eka.core.exceptions import ValidationError
from eka.domain.ingestion.models import LoadRequest, RawDocument
from eka.domain.ports import DocumentLoader
from eka.domain.value_objects import DocumentMetadata, SourceType
from eka.infrastructure.loaders.http import HttpClient, HttpxClient, html_to_text


class WebLoader(DocumentLoader):
    """Fetches a URL and extracts its readable text and title."""

    def __init__(self, http_client: HttpClient | None = None) -> None:
        self._http = http_client or HttpxClient()

    def supports(self, source_type: SourceType) -> bool:
        return source_type == SourceType.WEB

    async def load(self, request: LoadRequest) -> list[RawDocument]:
        if not request.uri:
            raise ValidationError("Web ingestion requires a 'uri'.")

        raw = await self._http.get_bytes(request.uri)
        title, text = html_to_text(raw.decode("utf-8", errors="replace"))

        metadata = DocumentMetadata(
            source=request.uri,
            title=title or request.uri,
            extra=dict(request.extra),
        )
        return [RawDocument(content=text, source_type=SourceType.WEB, metadata=metadata)]


__all__ = ["WebLoader"]
