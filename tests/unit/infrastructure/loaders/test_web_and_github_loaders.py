"""Unit tests for the network loaders (Web, GitHub) using a fake HTTP client."""

from __future__ import annotations

import gzip
import io
import tarfile

import pytest

from eka.core.exceptions import ValidationError
from eka.domain.ingestion.models import LoadRequest
from eka.domain.value_objects import SourceType
from eka.infrastructure.loaders import GithubLoader, WebLoader
from eka.infrastructure.loaders.http import html_to_text
from tests.support.fakes import FakeHttpClient


@pytest.mark.unit
def test_html_to_text_extracts_title_and_skips_scripts() -> None:
    html = (
        "<html><head><title>Page Title</title>"
        "<style>.x{}</style></head>"
        "<body><script>ignore()</script><p>Hello</p><p>World</p></body></html>"
    )
    title, text = html_to_text(html)
    assert title == "Page Title"
    assert "Hello" in text and "World" in text
    assert "ignore()" not in text


@pytest.mark.unit
async def test_web_loader_fetches_and_parses() -> None:
    http = FakeHttpClient(
        {"https://example.com": b"<title>Ex</title><body><p>Body text</p></body>"}
    )
    [raw] = await WebLoader(http).load(
        LoadRequest(source_type=SourceType.WEB, uri="https://example.com")
    )
    assert raw.source_type == SourceType.WEB
    assert raw.metadata.title == "Ex"
    assert "Body text" in raw.content
    assert http.requested == ["https://example.com"]


@pytest.mark.unit
async def test_web_loader_requires_uri() -> None:
    with pytest.raises(ValidationError):
        await WebLoader(FakeHttpClient()).load(LoadRequest(source_type=SourceType.WEB, data=b"x"))


def _make_tarball(files: dict[str, str]) -> bytes:
    """Build a gzip tarball nested under a top-level dir, like GitHub's API."""
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w") as tar:
        for path, content in files.items():
            data = content.encode("utf-8")
            info = tarfile.TarInfo(name=f"owner-repo-abc123/{path}")
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return gzip.compress(raw.getvalue())


@pytest.mark.unit
async def test_github_loader_extracts_supported_files() -> None:
    tarball = _make_tarball(
        {
            "README.md": "# Project\nhello",
            "src/main.py": "print('hi')",
            "image.png": "binarydata",  # filtered out (unsupported extension)
            "empty.txt": "   ",  # filtered out (blank)
        }
    )
    http = FakeHttpClient({"api.github.com/repos/owner/repo/tarball": tarball})

    docs = await GithubLoader(http).load(
        LoadRequest(source_type=SourceType.GITHUB, uri="https://github.com/owner/repo")
    )

    sources = sorted(d.metadata.source for d in docs)
    assert sources == ["github://owner/repo/README.md", "github://owner/repo/src/main.py"]


@pytest.mark.unit
async def test_github_loader_requires_uri_and_valid_ref() -> None:
    with pytest.raises(ValidationError):
        await GithubLoader(FakeHttpClient()).load(
            LoadRequest(source_type=SourceType.GITHUB, data=b"x")
        )


@pytest.mark.unit
@pytest.mark.parametrize(
    ("uri", "expected"),
    [
        ("owner/repo", ("owner", "repo", None)),
        ("https://github.com/owner/repo", ("owner", "repo", None)),
        ("https://github.com/owner/repo.git", ("owner", "repo", None)),
        ("github.com/owner/repo/tree/dev", ("owner", "repo", "dev")),
    ],
)
def test_github_uri_parsing(uri: str, expected: tuple[str, str, str | None]) -> None:
    assert GithubLoader._parse_uri(uri) == expected


@pytest.mark.unit
def test_github_invalid_uri() -> None:
    with pytest.raises(ValidationError):
        GithubLoader._parse_uri("just-owner")
