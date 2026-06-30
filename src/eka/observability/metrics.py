"""Prometheus metric definitions and recording helpers.

Collectors are registered on the default registry, which also exposes process
CPU/memory and Python runtime metrics out of the box (on Linux). The metered
wrappers in :mod:`eka.observability.metered` and the API layer feed these.
"""

from __future__ import annotations

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

_LATENCY_BUCKETS = (0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0)

# --- HTTP -----------------------------------------------------------------
HTTP_REQUESTS = Counter(
    "eka_http_requests_total",
    "Total HTTP requests.",
    ["method", "path", "status"],
)
HTTP_LATENCY = Histogram(
    "eka_http_request_duration_seconds",
    "HTTP request latency in seconds.",
    ["method", "path"],
    buckets=_LATENCY_BUCKETS,
)

# --- RAG pipeline ---------------------------------------------------------
QUESTIONS = Counter("eka_rag_questions_total", "Total questions asked.")
ERRORS = Counter("eka_errors_total", "Total errors.", ["code"])

EMBEDDING_LATENCY = Histogram(
    "eka_embedding_duration_seconds",
    "Embedding latency in seconds.",
    ["operation"],
    buckets=_LATENCY_BUCKETS,
)
RETRIEVAL_LATENCY = Histogram(
    "eka_retrieval_duration_seconds",
    "Retrieval latency in seconds.",
    ["retriever"],
    buckets=_LATENCY_BUCKETS,
)
VECTOR_SEARCH_LATENCY = Histogram(
    "eka_vector_search_duration_seconds",
    "Vector store search latency in seconds.",
    buckets=_LATENCY_BUCKETS,
)
LLM_LATENCY = Histogram(
    "eka_llm_request_duration_seconds",
    "LLM generation latency in seconds.",
    ["provider", "model"],
    buckets=_LATENCY_BUCKETS,
)
LLM_TOKENS = Counter(
    "eka_llm_tokens_total",
    "Total LLM tokens consumed.",
    ["model", "kind"],
)
LLM_COST = Counter(
    "eka_llm_cost_usd_total",
    "Estimated LLM cost in USD.",
    ["model"],
)

# --- Ingestion ------------------------------------------------------------
INGESTED_DOCUMENTS = Counter("eka_ingested_documents_total", "Documents ingested.")
INGESTED_CHUNKS = Counter("eka_ingested_chunks_total", "Chunks produced by ingestion.")


def observe_http_request(method: str, path: str, status: int, duration_seconds: float) -> None:
    """Record one HTTP request's count and latency."""
    HTTP_REQUESTS.labels(method=method, path=path, status=str(status)).inc()
    HTTP_LATENCY.labels(method=method, path=path).observe(duration_seconds)


def record_question() -> None:
    """Increment the questions-asked counter."""
    QUESTIONS.inc()


def record_error(code: str) -> None:
    """Increment the error counter for a stable error code."""
    ERRORS.labels(code=code).inc()


def record_ingestion(documents: int, chunks: int) -> None:
    """Record ingested document and chunk counts."""
    INGESTED_DOCUMENTS.inc(documents)
    INGESTED_CHUNKS.inc(chunks)


def render_metrics() -> bytes:
    """Render all metrics in the Prometheus text exposition format."""
    return generate_latest()


__all__ = [
    "CONTENT_TYPE_LATEST",
    "EMBEDDING_LATENCY",
    "LLM_COST",
    "LLM_LATENCY",
    "LLM_TOKENS",
    "RETRIEVAL_LATENCY",
    "VECTOR_SEARCH_LATENCY",
    "observe_http_request",
    "record_error",
    "record_ingestion",
    "record_question",
    "render_metrics",
]
