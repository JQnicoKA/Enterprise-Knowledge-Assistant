"""Pydantic request/response models for the v1 API and domain mappers."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field, model_validator

from eka.domain.entities import Answer, Document
from eka.domain.value_objects import SourceType


# --- Ask ------------------------------------------------------------------
class AskRequest(BaseModel):
    """A question to answer over the knowledge base."""

    question: str = Field(min_length=1, max_length=4000)
    top_k: int = Field(default=5, ge=1, le=50)
    rerank_top_k: int | None = Field(default=None, ge=1, le=50)
    filters: dict[str, str] = Field(default_factory=dict)


class TokenUsageModel(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    cost_usd: float | None = None


class CitationModel(BaseModel):
    marker: int
    document_id: str
    chunk_id: str
    source: str
    snippet: str
    score: float
    page: int | None = None


class AskResponse(BaseModel):
    question: str
    answer: str
    citations: list[CitationModel]
    confidence: float
    model: str
    latency_ms: float
    usage: TokenUsageModel | None = None


# --- Documents ------------------------------------------------------------
class IngestRequest(BaseModel):
    """Ingest a URI-based source (web/github) or inline text/markdown."""

    source_type: SourceType
    uri: str | None = None
    text: str | None = None
    title: str | None = None
    tags: list[str] = Field(default_factory=list)
    extra: dict[str, str] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _require_uri_or_text(self) -> IngestRequest:
        if not self.uri and not self.text:
            raise ValueError("Provide either 'uri' or 'text'.")
        return self


class DocumentResponse(BaseModel):
    id: str
    source_type: str
    status: str
    title: str | None
    source: str
    chunk_count: int
    error: str | None
    created_at: datetime
    updated_at: datetime


class IngestResponse(BaseModel):
    documents: list[DocumentResponse]
    indexed: int


class DocumentList(BaseModel):
    items: list[DocumentResponse]
    limit: int
    offset: int
    count: int


# --- Mappers --------------------------------------------------------------
def to_document_response(document: Document) -> DocumentResponse:
    """Map a domain :class:`Document` to its API representation."""
    return DocumentResponse(
        id=str(document.id),
        source_type=str(document.source_type),
        status=str(document.status),
        title=document.metadata.title,
        source=document.metadata.source,
        chunk_count=document.chunk_count,
        error=document.error,
        created_at=document.created_at,
        updated_at=document.updated_at,
    )


def to_ask_response(answer: Answer) -> AskResponse:
    """Map a domain :class:`Answer` to its API representation."""
    usage = None
    if answer.usage is not None:
        usage = TokenUsageModel(
            prompt_tokens=answer.usage.prompt_tokens,
            completion_tokens=answer.usage.completion_tokens,
            total_tokens=answer.usage.total_tokens,
            cost_usd=answer.usage.cost_usd,
        )
    return AskResponse(
        question=answer.question,
        answer=answer.text,
        citations=[
            CitationModel(
                marker=c.marker,
                document_id=str(c.document_id),
                chunk_id=str(c.chunk_id),
                source=c.source,
                snippet=c.snippet,
                score=c.score,
                page=c.location.page if c.location else None,
            )
            for c in answer.citations
        ],
        confidence=answer.confidence,
        model=answer.model,
        latency_ms=answer.latency_ms,
        usage=usage,
    )


__all__ = [
    "AskRequest",
    "AskResponse",
    "CitationModel",
    "DocumentList",
    "DocumentResponse",
    "IngestRequest",
    "IngestResponse",
    "TokenUsageModel",
    "to_ask_response",
    "to_document_response",
]
