"""Shared helpers for document loaders."""

from __future__ import annotations

from pathlib import PurePosixPath


def title_from_filename(filename: str | None) -> str | None:
    """Derive a human-readable title from a filename (stem, de-slugified)."""
    if not filename:
        return None
    stem = PurePosixPath(filename).stem
    cleaned = stem.replace("_", " ").replace("-", " ").strip()
    return cleaned or None


def title_from_markdown(text: str) -> str | None:
    """Return the first level-1 Markdown heading, if any."""
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("# "):
            return stripped[2:].strip() or None
    return None


__all__ = ["title_from_filename", "title_from_markdown"]
