"""Build an in-memory :class:`Container` for API integration tests."""

from __future__ import annotations

from eka.api.container import Container
from eka.core.config import Settings
from eka.infrastructure.cache import InMemoryCache
from eka.infrastructure.database.engine import Database
from eka.infrastructure.embeddings import create_embedder
from eka.infrastructure.repositories import SqlAlchemyDocumentRepository
from eka.infrastructure.vector_store import QdrantVectorStore


def build_test_container(settings: Settings, database: Database) -> Container:
    """Assemble a fully in-memory container (SQLite DB, in-memory Qdrant/cache)."""
    repository = SqlAlchemyDocumentRepository(database.session_factory)
    embedder = create_embedder(settings)
    vector_store = QdrantVectorStore.in_memory(collection="test", vector_size=embedder.dimension)
    return Container.assemble(
        settings=settings,
        repository=repository,
        cache=InMemoryCache(),
        embedder=embedder,
        vector_store=vector_store,
        database=database,
    )


__all__ = ["build_test_container"]
