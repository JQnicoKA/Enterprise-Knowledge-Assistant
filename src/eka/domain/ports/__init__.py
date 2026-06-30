"""Domain ports: abstract interfaces implemented by the infrastructure layer.

Defining these contracts in the domain (and depending on them from the
application layer) is the Dependency Inversion Principle in action: business
logic never depends on a concrete database, vector store or LLM provider.
"""

from __future__ import annotations

from eka.domain.ports.cache import Cache
from eka.domain.ports.chunk_provider import ChunkProvider
from eka.domain.ports.chunker import Chunker
from eka.domain.ports.embedder import Embedder
from eka.domain.ports.llm import LLM, LLMResponse
from eka.domain.ports.loader import DocumentLoader
from eka.domain.ports.repositories import DocumentRepository
from eka.domain.ports.reranker import Reranker
from eka.domain.ports.retriever import Retriever
from eka.domain.ports.vector_store import VectorStore

__all__ = [
    "LLM",
    "Cache",
    "ChunkProvider",
    "Chunker",
    "DocumentLoader",
    "DocumentRepository",
    "Embedder",
    "LLMResponse",
    "Reranker",
    "Retriever",
    "VectorStore",
]
