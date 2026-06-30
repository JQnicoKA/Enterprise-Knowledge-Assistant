"""Composition root: builds and owns the application's wired dependencies.

The :class:`Container` is the single place where concrete adapters are chosen and
use cases are assembled. Production builds it from settings; tests construct it
directly with in-memory adapters. Endpoints depend only on the container, never
on construction details.
"""

from __future__ import annotations

from dataclasses import dataclass

from eka.api.schemas import ComponentStatus
from eka.api.security import RateLimiter
from eka.application.use_cases import (
    AskQuestionUseCase,
    IndexDocumentUseCase,
    IngestDocumentUseCase,
)
from eka.core.config import Settings
from eka.core.logging import get_logger
from eka.domain.entities import Document
from eka.domain.ingestion.chunking import RecursiveCharacterChunker
from eka.domain.ingestion.models import LoadRequest
from eka.domain.ports import Cache, DocumentRepository, Embedder, Reranker, Retriever, VectorStore
from eka.domain.value_objects import DocumentId
from eka.infrastructure.cache import RedisCache
from eka.infrastructure.database import Database, create_database
from eka.infrastructure.embeddings import create_embedder
from eka.infrastructure.llm import create_llm
from eka.infrastructure.loaders import LoaderRegistry
from eka.infrastructure.repositories import SqlAlchemyDocumentRepository
from eka.infrastructure.retrieval import (
    BM25Retriever,
    HybridRetriever,
    LexicalReranker,
    RepositoryChunkProvider,
    VectorRetriever,
)
from eka.infrastructure.vector_store import QdrantVectorStore
from eka.observability import (
    MeteredEmbedder,
    MeteredLLM,
    MeteredRetriever,
    MeteredVectorStore,
)

_logger = get_logger("eka.container")


@dataclass(slots=True)
class Container:
    """Holds wired adapters and use cases for the application's lifetime."""

    settings: Settings
    cache: Cache
    embedder: Embedder
    vector_store: VectorStore
    document_repository: DocumentRepository
    bm25_retriever: BM25Retriever
    retriever: Retriever
    reranker: Reranker | None
    ingest_use_case: IngestDocumentUseCase
    index_use_case: IndexDocumentUseCase
    ask_use_case: AskQuestionUseCase
    rate_limiter: RateLimiter
    database: Database | None = None

    @classmethod
    def from_settings(cls, settings: Settings) -> Container:
        """Build a production container from settings (clients connect lazily)."""
        database = create_database(settings)
        repository = SqlAlchemyDocumentRepository(database.session_factory)
        cache = RedisCache.from_settings(settings)
        embedder = create_embedder(settings)
        vector_store = QdrantVectorStore.from_settings(settings, vector_size=embedder.dimension)
        return cls.assemble(
            settings=settings,
            database=database,
            repository=repository,
            cache=cache,
            embedder=embedder,
            vector_store=vector_store,
        )

    @classmethod
    def assemble(
        cls,
        *,
        settings: Settings,
        repository: DocumentRepository,
        cache: Cache,
        embedder: Embedder,
        vector_store: VectorStore,
        database: Database | None = None,
    ) -> Container:
        """Assemble retrievers and use cases from already-built adapters.

        Adapters are wrapped in metering decorators so timings/cost are recorded
        at the infrastructure boundary, keeping the domain Prometheus-free.
        """
        embedder = MeteredEmbedder(embedder)
        vector_store = MeteredVectorStore(vector_store)

        bm25 = BM25Retriever(RepositoryChunkProvider(repository))
        vector_retriever = VectorRetriever(embedder=embedder, vector_store=vector_store)
        retriever: Retriever = MeteredRetriever(HybridRetriever([vector_retriever, bm25]))
        reranker: Reranker = LexicalReranker()
        llm = MeteredLLM(create_llm(settings), provider=str(settings.llm.provider))
        return cls(
            settings=settings,
            cache=cache,
            embedder=embedder,
            vector_store=vector_store,
            document_repository=repository,
            bm25_retriever=bm25,
            retriever=retriever,
            reranker=reranker,
            ingest_use_case=IngestDocumentUseCase(
                loader=LoaderRegistry.default(),
                chunker=RecursiveCharacterChunker(),
                repository=repository,
            ),
            index_use_case=IndexDocumentUseCase(
                embedder=embedder, vector_store=vector_store, repository=repository
            ),
            ask_use_case=AskQuestionUseCase(
                retriever=retriever,
                llm=llm,
                reranker=reranker,
                cache=cache,
                cache_ttl=settings.redis.ttl_seconds or None,
            ),
            rate_limiter=RateLimiter(settings.security.rate_limit_per_minute),
            database=database,
        )

    # -- Lifecycle ---------------------------------------------------------
    async def startup(self) -> None:
        """Hook for resource warm-up (currently a no-op; schema via Alembic)."""
        _logger.info("container_startup", provider=str(self.settings.llm.provider))

    async def shutdown(self) -> None:
        """Release owned resources (DB pool, vector store and cache clients)."""
        if self.database is not None:
            await self.database.dispose()
        close = getattr(self.vector_store, "close", None)
        if close is not None:
            await close()
        cache_close = getattr(self.cache, "close", None)
        if cache_close is not None:
            await cache_close()
        _logger.info("container_shutdown")

    # -- Orchestration helpers --------------------------------------------
    async def ingest_and_index(self, request: LoadRequest) -> list[Document]:
        """Ingest a source, index every produced document, refresh search."""
        documents = await self.ingest_use_case.execute(request)
        for document in documents:
            await self.index_use_case.execute(document.id)
        await self.refresh_search_index()
        return [await self.document_repository.get(doc.id) for doc in documents]

    async def reindex(self, document_id: DocumentId) -> Document:
        """Re-embed and re-index a single document, then refresh search."""
        document = await self.index_use_case.execute(document_id)
        await self.refresh_search_index()
        return document

    async def refresh_search_index(self) -> int:
        """Rebuild the lexical (BM25) index from the repository."""
        await self.bm25_retriever.refresh()
        return 0

    # -- Health ------------------------------------------------------------
    async def health(self) -> dict[str, ComponentStatus]:
        """Return the status of each backing dependency."""
        checks: dict[str, ComponentStatus] = {}
        if self.database is not None:
            checks["database"] = _status(await self.database.ping())
        checks["cache"] = _status(await self.cache.ping())
        vs_health = getattr(self.vector_store, "health", None)
        if vs_health is not None:
            checks["vector_store"] = _status(await vs_health())
        return checks


def _status(ok: bool) -> ComponentStatus:
    return ComponentStatus.OK if ok else ComponentStatus.DOWN


__all__ = ["Container"]
