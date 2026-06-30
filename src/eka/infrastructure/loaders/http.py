"""HTTP access seam and HTML-to-text extraction for web/GitHub loaders.

Network I/O sits behind the :class:`HttpClient` protocol so loaders can be
unit-tested offline with a fake client.
"""

from __future__ import annotations

from collections.abc import Mapping
from html.parser import HTMLParser
from typing import Protocol

import httpx


class HttpClient(Protocol):
    """Minimal async HTTP client returning raw bytes for a URL."""

    async def get_bytes(self, url: str, *, headers: Mapping[str, str] | None = None) -> bytes:
        """Fetch ``url`` and return the response body as bytes."""
        ...


class HttpxClient:
    """Default :class:`HttpClient` backed by ``httpx``."""

    def __init__(self, *, timeout: float = 30.0) -> None:
        self._timeout = timeout

    async def get_bytes(self, url: str, *, headers: Mapping[str, str] | None = None) -> bytes:
        async with httpx.AsyncClient(timeout=self._timeout, follow_redirects=True) as client:
            response = await client.get(url, headers=dict(headers) if headers else None)
            response.raise_for_status()
            return response.content


class _HTMLTextExtractor(HTMLParser):
    """Collects visible text and the document title from HTML."""

    _SKIP = frozenset({"script", "style", "noscript"})
    _BLOCK = frozenset(
        {
            "p",
            "div",
            "br",
            "li",
            "tr",
            "section",
            "article",
            "header",
            "footer",
            "h1",
            "h2",
            "h3",
            "h4",
            "h5",
            "h6",
        }
    )

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.text_parts: list[str] = []
        self.title_parts: list[str] = []
        self._skip_depth = 0
        self._in_title = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in self._SKIP:
            self._skip_depth += 1
        elif tag == "title":
            self._in_title = True
        elif tag in self._BLOCK:
            self.text_parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in self._SKIP and self._skip_depth > 0:
            self._skip_depth -= 1
        elif tag == "title":
            self._in_title = False
        elif tag in self._BLOCK:
            self.text_parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._skip_depth:
            return
        if self._in_title:
            self.title_parts.append(data)
        else:
            self.text_parts.append(data)


def html_to_text(html: str) -> tuple[str | None, str]:
    """Extract ``(title, text)`` from an HTML document."""
    parser = _HTMLTextExtractor()
    parser.feed(html)
    title = "".join(parser.title_parts).strip() or None
    return title, "".join(parser.text_parts)


__all__ = ["HttpClient", "HttpxClient", "html_to_text"]
