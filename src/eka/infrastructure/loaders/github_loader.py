"""Loader for GitHub repositories (via the tarball API).

The repository is downloaded as a gzip tarball and extracted in memory, so no
``git`` binary is required. Text files matching a curated allow-list are turned
into one raw document each.
"""

from __future__ import annotations

import io
import tarfile
from pathlib import PurePosixPath

from eka.core.exceptions import ValidationError
from eka.domain.ingestion.models import LoadRequest, RawDocument
from eka.domain.ports import DocumentLoader
from eka.domain.value_objects import DocumentMetadata, SourceType
from eka.infrastructure.loaders.http import HttpClient, HttpxClient

ALLOWED_EXTENSIONS = frozenset(
    {
        ".md",
        ".markdown",
        ".rst",
        ".txt",
        ".py",
        ".js",
        ".ts",
        ".tsx",
        ".jsx",
        ".java",
        ".go",
        ".rs",
        ".rb",
        ".php",
        ".c",
        ".h",
        ".cpp",
        ".cs",
        ".json",
        ".yaml",
        ".yml",
        ".toml",
        ".ini",
        ".cfg",
        ".html",
        ".css",
        ".sh",
    }
)


class GithubLoader(DocumentLoader):
    """Ingests text files from a public GitHub repository."""

    def __init__(
        self,
        http_client: HttpClient | None = None,
        *,
        max_files: int = 500,
        max_file_bytes: int = 1_000_000,
    ) -> None:
        self._http = http_client or HttpxClient()
        self._max_files = max_files
        self._max_file_bytes = max_file_bytes

    def supports(self, source_type: SourceType) -> bool:
        return source_type == SourceType.GITHUB

    async def load(self, request: LoadRequest) -> list[RawDocument]:
        if not request.uri:
            raise ValidationError("GitHub ingestion requires a 'uri' (owner/repo or URL).")

        owner, repo, ref = self._parse_uri(request.uri)
        url = f"https://api.github.com/repos/{owner}/{repo}/tarball"
        if ref:
            url = f"{url}/{ref}"

        headers = {"Accept": "application/vnd.github+json"}
        token = request.extra.get("token")
        if token:
            headers["Authorization"] = f"Bearer {token}"

        data = await self._http.get_bytes(url, headers=headers)
        documents = self._extract(data, owner=owner, repo=repo, extra=dict(request.extra))

        if not documents:
            raise ValidationError("No supported text files found in the repository.")
        return documents

    def _extract(
        self, data: bytes, *, owner: str, repo: str, extra: dict[str, str]
    ) -> list[RawDocument]:
        documents: list[RawDocument] = []
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
            for member in tar.getmembers():
                if not member.isfile() or member.size > self._max_file_bytes:
                    continue
                relative = self._strip_top_dir(member.name)
                if not relative or PurePosixPath(relative).suffix.lower() not in ALLOWED_EXTENSIONS:
                    continue
                extracted = tar.extractfile(member)
                if extracted is None:
                    continue
                content = extracted.read().decode("utf-8", errors="replace")
                if not content.strip():
                    continue
                documents.append(
                    RawDocument(
                        content=content,
                        source_type=SourceType.GITHUB,
                        metadata=DocumentMetadata(
                            source=f"github://{owner}/{repo}/{relative}",
                            title=relative,
                            extra=extra,
                        ),
                    )
                )
                if len(documents) >= self._max_files:
                    break
        return documents

    @staticmethod
    def _strip_top_dir(name: str) -> str:
        # GitHub tarballs nest everything under a single "owner-repo-sha/" folder.
        _, _, rest = name.partition("/")
        return rest

    @staticmethod
    def _parse_uri(uri: str) -> tuple[str, str, str | None]:
        cleaned = uri.strip().removesuffix(".git")
        for prefix in ("https://github.com/", "http://github.com/", "github.com/"):
            cleaned = cleaned.removeprefix(prefix)
        ref: str | None = None
        if "/tree/" in cleaned:
            cleaned, _, ref = cleaned.partition("/tree/")
        parts = [part for part in cleaned.split("/") if part]
        if len(parts) < 2:
            raise ValidationError(f"Invalid GitHub repository reference: {uri!r}")
        return parts[0], parts[1], ref or None


__all__ = ["ALLOWED_EXTENSIONS", "GithubLoader"]
