"""In-memory fake implementations of the domain ports.

These let the application layer be tested without any infrastructure. They are
deliberately simple but honour each port's contract, and are reused across
later steps until the real adapters land.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from eka.core.exceptions import ExternalServiceError
from eka.domain.entities import Chunk, Document, Query, ScoredChunk
from eka.domain.exceptions import DocumentNotFoundError
from eka.domain.ports import (
    LLM,
    ChunkProvider,
    DocumentRepository,
    Embedder,
    LLMResponse,
    Reranker,
    Retriever,
    VectorStore,
)
from eka.domain.value_objects import DocumentId, Embedding, TokenUsage


class FakeEmbedder(Embedder):
    """Deterministic embedder producing fixed-dimension vectors."""

    def __init__(self, dimension: int = 3) -> None:
        self._dimension = dimension

    @property
    def dimension(self) -> int:
        return self._dimension

    def _embed(self, text: str) -> Embedding:
        base = float(len(text) % 10) / 10.0
        return Embedding(tuple((base + i * 0.01) for i in range(self._dimension)))

    async def embed_documents(self, texts: Sequence[str]) -> list[Embedding]:
        return [self._embed(text) for text in texts]

    async def embed_query(self, text: str) -> Embedding:
        return self._embed(text)


class FakeVectorStore(VectorStore):
    """Stores chunks in a dict and returns them in insertion order on search."""

    def __init__(self) -> None:
        self.chunks: dict[str, Chunk] = {}

    async def upsert(self, chunks: Sequence[Chunk]) -> None:
        for chunk in chunks:
            self.chunks[str(chunk.id)] = chunk

    async def search(
        self,
        embedding: Embedding,
        *,
        top_k: int,
        filters: Mapping[str, str] | None = None,
    ) -> list[ScoredChunk]:
        items = list(self.chunks.values())[:top_k]
        return [ScoredChunk(chunk=c, score=1.0 - i * 0.01) for i, c in enumerate(items)]

    async def delete_by_document(self, document_id: DocumentId) -> None:
        self.chunks = {cid: c for cid, c in self.chunks.items() if c.document_id != document_id}


class FakeRetriever(Retriever):
    """Returns a preconfigured candidate list and records the last query."""

    def __init__(self, candidates: Sequence[ScoredChunk] | None = None) -> None:
        self.candidates = list(candidates or [])
        self.last_query: Query | None = None

    async def retrieve(self, query: Query) -> list[ScoredChunk]:
        self.last_query = query
        return list(self.candidates)


class FakeReranker(Reranker):
    """Reverses candidate order and re-scores, so its effect is observable."""

    def __init__(self) -> None:
        self.called = False

    async def rerank(self, query: Query, candidates: Sequence[ScoredChunk]) -> list[ScoredChunk]:
        self.called = True
        reversed_candidates = list(reversed(candidates))
        return [
            ScoredChunk(chunk=sc.chunk, score=float(len(candidates) - i), method="rerank")
            for i, sc in enumerate(reversed_candidates)
        ]


class FakeLLM(LLM):
    """Returns a canned answer and records the prompt it received."""

    def __init__(self, text: str = "Answer grounded in context [1].", model: str = "fake") -> None:
        self._text = text
        self._model = model
        self.last_prompt: str | None = None
        self.last_system: str | None = None

    async def generate(self, *, prompt: str, system: str | None = None) -> LLMResponse:
        self.last_prompt = prompt
        self.last_system = system
        return LLMResponse(
            text=self._text,
            model=self._model,
            usage=TokenUsage(prompt_tokens=len(prompt.split()), completion_tokens=5),
        )


class InMemoryDocumentRepository(DocumentRepository):
    """Dict-backed document repository for tests."""

    def __init__(self) -> None:
        self._store: dict[str, Document] = {}

    async def add(self, document: Document) -> None:
        self._store[str(document.id)] = document

    async def update(self, document: Document) -> None:
        if str(document.id) not in self._store:
            raise DocumentNotFoundError(f"Document {document.id} not found.")
        self._store[str(document.id)] = document

    async def get(self, document_id: DocumentId) -> Document:
        document = self._store.get(str(document_id))
        if document is None:
            raise DocumentNotFoundError(f"Document {document_id} not found.")
        return document

    async def get_or_none(self, document_id: DocumentId) -> Document | None:
        return self._store.get(str(document_id))

    async def list(self, *, limit: int = 50, offset: int = 0) -> list[Document]:
        documents = sorted(self._store.values(), key=lambda d: d.created_at, reverse=True)
        return documents[offset : offset + limit]

    async def delete(self, document_id: DocumentId) -> None:
        if str(document_id) not in self._store:
            raise DocumentNotFoundError(f"Document {document_id} not found.")
        del self._store[str(document_id)]


class FakeChunkProvider(ChunkProvider):
    """Returns a fixed list of chunks as the BM25 corpus."""

    def __init__(self, chunks: Sequence[Chunk] | None = None) -> None:
        self.chunks = list(chunks or [])

    async def iter_chunks(self) -> list[Chunk]:
        return list(self.chunks)


class FakeHttpClient:
    """Maps URLs to canned byte responses for offline loader tests."""

    def __init__(self, responses: Mapping[str, bytes] | None = None) -> None:
        self.responses = dict(responses or {})
        self.requested: list[str] = []

    async def get_bytes(self, url: str, *, headers: Mapping[str, str] | None = None) -> bytes:
        self.requested.append(url)
        for key, value in self.responses.items():
            if key in url:
                return value
        raise ExternalServiceError(f"No fake response registered for {url!r}.")


__all__ = [
    "FakeChunkProvider",
    "FakeEmbedder",
    "FakeHttpClient",
    "FakeLLM",
    "FakeReranker",
    "FakeRetriever",
    "FakeVectorStore",
    "InMemoryDocumentRepository",
]
