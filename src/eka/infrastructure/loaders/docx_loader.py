"""Loader for DOCX files (text extraction via python-docx)."""

from __future__ import annotations

import io

import docx

from eka.core.exceptions import ValidationError
from eka.domain.ingestion.models import LoadRequest, RawDocument
from eka.domain.ports import DocumentLoader
from eka.domain.value_objects import DocumentMetadata, SourceType
from eka.infrastructure.loaders.base import title_from_filename


class DocxLoader(DocumentLoader):
    """Extracts paragraph text from a Word document."""

    def supports(self, source_type: SourceType) -> bool:
        return source_type == SourceType.DOCX

    async def load(self, request: LoadRequest) -> list[RawDocument]:
        if request.data is None:
            raise ValidationError("DOCX ingestion requires file 'data'.")

        try:
            document = docx.Document(io.BytesIO(request.data))
        except Exception as exc:
            raise ValidationError(f"Failed to parse DOCX: {exc}") from exc

        content = "\n".join(paragraph.text for paragraph in document.paragraphs)
        doc_title = (document.core_properties.title or "").strip() or None
        title = doc_title or title_from_filename(request.filename)
        source = request.uri or request.filename or "docx"

        metadata = DocumentMetadata(source=source, title=title, extra=dict(request.extra))
        return [RawDocument(content=content, source_type=SourceType.DOCX, metadata=metadata)]


__all__ = ["DocxLoader"]
