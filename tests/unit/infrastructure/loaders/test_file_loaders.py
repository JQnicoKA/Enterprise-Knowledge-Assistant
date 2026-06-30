"""Unit tests for the file-based loaders (Markdown, PDF, DOCX)."""

from __future__ import annotations

import io

import docx
import pytest
from fpdf import FPDF

from eka.core.exceptions import ValidationError
from eka.domain.ingestion.models import LoadRequest
from eka.domain.value_objects import SourceType
from eka.infrastructure.loaders import DocxLoader, MarkdownLoader, PdfLoader


@pytest.mark.unit
async def test_markdown_loader_extracts_title_from_heading() -> None:
    data = b"# My Title\n\nSome **content** here."
    request = LoadRequest(source_type=SourceType.MARKDOWN, data=data, filename="notes.md")

    [raw] = await MarkdownLoader().load(request)

    assert raw.source_type == SourceType.MARKDOWN
    assert raw.metadata.title == "My Title"
    assert raw.metadata.source == "notes.md"
    assert "content" in raw.content


@pytest.mark.unit
async def test_markdown_loader_supports_and_requires_data() -> None:
    loader = MarkdownLoader()
    assert loader.supports(SourceType.TEXT)
    assert not loader.supports(SourceType.PDF)
    with pytest.raises(ValidationError):
        await loader.load(LoadRequest(source_type=SourceType.MARKDOWN, uri="x://only-uri"))


@pytest.mark.unit
async def test_text_loader_falls_back_to_filename_title() -> None:
    request = LoadRequest(
        source_type=SourceType.TEXT, data=b"plain body", filename="my_report-v2.txt"
    )
    [raw] = await MarkdownLoader().load(request)
    assert raw.metadata.title == "my report v2"


@pytest.mark.unit
async def test_pdf_loader_roundtrips_text() -> None:
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=12)
    pdf.cell(0, 10, "Hello from PDF")
    data = bytes(pdf.output())

    [raw] = await PdfLoader().load(
        LoadRequest(source_type=SourceType.PDF, data=data, filename="doc.pdf")
    )

    assert raw.source_type == SourceType.PDF
    assert "Hello from PDF" in raw.content


@pytest.mark.unit
async def test_pdf_loader_rejects_invalid_bytes() -> None:
    with pytest.raises(ValidationError):
        await PdfLoader().load(
            LoadRequest(source_type=SourceType.PDF, data=b"not a pdf", filename="x.pdf")
        )


@pytest.mark.unit
async def test_docx_loader_extracts_paragraphs() -> None:
    document = docx.Document()
    document.add_paragraph("First paragraph.")
    document.add_paragraph("Second paragraph.")
    buffer = io.BytesIO()
    document.save(buffer)

    [raw] = await DocxLoader().load(
        LoadRequest(source_type=SourceType.DOCX, data=buffer.getvalue(), filename="report.docx")
    )

    assert raw.source_type == SourceType.DOCX
    assert "First paragraph." in raw.content
    assert "Second paragraph." in raw.content
    assert raw.metadata.title == "report"
