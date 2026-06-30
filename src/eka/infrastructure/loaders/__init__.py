"""Concrete document loaders and the registry that composes them."""

from __future__ import annotations

from eka.infrastructure.loaders.docx_loader import DocxLoader
from eka.infrastructure.loaders.github_loader import GithubLoader
from eka.infrastructure.loaders.markdown_loader import MarkdownLoader
from eka.infrastructure.loaders.pdf_loader import PdfLoader
from eka.infrastructure.loaders.registry import LoaderRegistry
from eka.infrastructure.loaders.web_loader import WebLoader

__all__ = [
    "DocxLoader",
    "GithubLoader",
    "LoaderRegistry",
    "MarkdownLoader",
    "PdfLoader",
    "WebLoader",
]
