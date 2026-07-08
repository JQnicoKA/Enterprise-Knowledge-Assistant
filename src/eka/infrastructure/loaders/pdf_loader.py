"""Loader for PDF files (robust text extraction via PyMuPDF/pypdf)."""

from __future__ import annotations

from eka.core.exceptions import ValidationError
from eka.domain.ingestion.models import LoadRequest, RawDocument
from eka.domain.ports import DocumentLoader
from eka.domain.value_objects import DocumentMetadata, SourceType
from eka.infrastructure.loaders.base import title_from_filename
from eka.infrastructure.loaders.pdf_extract import extract_pdf


class PdfLoader(DocumentLoader):
    """Extracts text from a PDF, concatenating pages into one raw document."""

    def supports(self, source_type: SourceType) -> bool:
        return source_type == SourceType.PDF

    async def load(self, request: LoadRequest) -> list[RawDocument]:
        if request.data is None:
            raise ValidationError("PDF ingestion requires file 'data'.")

        try:
            extraction = extract_pdf(request.data)
        except Exception as exc:
            raise ValidationError(f"Failed to parse PDF: {exc}") from exc

        title = extraction.title or title_from_filename(request.filename)
        source = request.uri or request.filename or "pdf"
        metadata = DocumentMetadata(source=source, title=title, extra=dict(request.extra))
        return [RawDocument(content=extraction.text, source_type=SourceType.PDF, metadata=metadata)]


__all__ = ["PdfLoader"]
