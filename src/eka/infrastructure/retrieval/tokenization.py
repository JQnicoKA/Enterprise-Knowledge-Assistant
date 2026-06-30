"""Shared tokenisation for lexical retrieval and reranking."""

from __future__ import annotations

import re
from collections.abc import Mapping

from eka.domain.entities import Chunk

_TOKEN_RE = re.compile(r"\w+", re.UNICODE)


def tokenize(text: str) -> list[str]:
    """Lowercase word tokenisation."""
    return _TOKEN_RE.findall(text.lower())


def metadata_matches(chunk: Chunk, filters: Mapping[str, str]) -> bool:
    """Return whether a chunk's metadata satisfies all filter key/values.

    Recognised keys: ``source``, ``title``, ``author``, ``language`` (exact
    match), ``tags`` (membership); any other key is matched against ``extra``.
    """
    metadata = chunk.metadata
    fields: dict[str, str | None] = {
        "source": metadata.source,
        "title": metadata.title,
        "author": metadata.author,
        "language": metadata.language,
    }
    for key, value in filters.items():
        if key in fields:
            if fields[key] != value:
                return False
        elif key == "tags":
            if value not in metadata.tags:
                return False
        elif metadata.extra.get(key) != value:
            return False
    return True


__all__ = ["metadata_matches", "tokenize"]
