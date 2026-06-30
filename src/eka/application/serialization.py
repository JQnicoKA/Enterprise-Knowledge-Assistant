"""Serialise an :class:`Answer` to/from a JSON-safe dict (for response caching)."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from eka.domain.entities import Answer
from eka.domain.value_objects import (
    ChunkId,
    ChunkLocation,
    Citation,
    DocumentId,
    TokenUsage,
)


def answer_to_dict(answer: Answer) -> dict[str, Any]:
    """Convert an :class:`Answer` into a JSON-serialisable dict."""
    return {
        "question": answer.question,
        "text": answer.text,
        "confidence": answer.confidence,
        "model": answer.model,
        "latency_ms": answer.latency_ms,
        "created_at": answer.created_at.isoformat(),
        "usage": _usage_to_dict(answer.usage),
        "citations": [_citation_to_dict(c) for c in answer.citations],
    }


def answer_from_dict(data: dict[str, Any]) -> Answer:
    """Rebuild an :class:`Answer` from :func:`answer_to_dict` output."""
    return Answer(
        question=data["question"],
        text=data["text"],
        citations=[_citation_from_dict(c) for c in data["citations"]],
        confidence=data["confidence"],
        model=data["model"],
        latency_ms=data["latency_ms"],
        usage=_usage_from_dict(data.get("usage")),
        created_at=datetime.fromisoformat(data["created_at"]),
    )


def _usage_to_dict(usage: TokenUsage | None) -> dict[str, Any] | None:
    if usage is None:
        return None
    return {
        "prompt_tokens": usage.prompt_tokens,
        "completion_tokens": usage.completion_tokens,
        "cost_usd": usage.cost_usd,
    }


def _usage_from_dict(data: dict[str, Any] | None) -> TokenUsage | None:
    if data is None:
        return None
    return TokenUsage(
        prompt_tokens=data["prompt_tokens"],
        completion_tokens=data["completion_tokens"],
        cost_usd=data.get("cost_usd"),
    )


def _citation_to_dict(citation: Citation) -> dict[str, Any]:
    location = citation.location
    return {
        "marker": citation.marker,
        "document_id": str(citation.document_id),
        "chunk_id": str(citation.chunk_id),
        "source": citation.source,
        "snippet": citation.snippet,
        "score": citation.score,
        "location": None
        if location is None
        else {
            "chunk_index": location.chunk_index,
            "page": location.page,
            "char_start": location.char_start,
            "char_end": location.char_end,
        },
    }


def _citation_from_dict(data: dict[str, Any]) -> Citation:
    location_data = data.get("location")
    location = (
        None
        if location_data is None
        else ChunkLocation(
            chunk_index=location_data["chunk_index"],
            page=location_data.get("page"),
            char_start=location_data.get("char_start"),
            char_end=location_data.get("char_end"),
        )
    )
    return Citation(
        marker=data["marker"],
        document_id=DocumentId.from_string(data["document_id"]),
        chunk_id=ChunkId.from_string(data["chunk_id"]),
        source=data["source"],
        snippet=data["snippet"],
        score=data["score"],
        location=location,
    )


__all__ = ["answer_from_dict", "answer_to_dict"]
