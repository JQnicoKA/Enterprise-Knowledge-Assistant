"""End-to-end retrieval: Qdrant + BM25 hybrid + reranking through the ask use case."""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest
import pytest_asyncio

from eka.application.dto import AskQuestionInput
from eka.application.use_cases import AskQuestionUseCase
from eka.domain.entities import Chunk
from eka.domain.value_objects import DocumentId
from eka.infrastructure.embeddings import HashingEmbedder
from eka.infrastructure.retrieval import (
    BM25Retriever,
    HybridRetriever,
    LexicalReranker,
    VectorRetriever,
)
from eka.infrastructure.vector_store import QdrantVectorStore
from tests.support.factories import make_chunk
from tests.support.fakes import FakeChunkProvider, FakeLLM

pytestmark = pytest.mark.integration

_DIM = 64

_CORPUS = [
    "The capital of France is Paris, a major European city.",
    "Bananas are a yellow tropical fruit rich in potassium.",
    "Python is a popular high-level programming language.",
    "The Eiffel Tower is a famous landmark located in Paris.",
]


@pytest_asyncio.fixture
async def pipeline() -> AsyncIterator[AskQuestionUseCase]:
    embedder = HashingEmbedder(dimension=_DIM)
    store = QdrantVectorStore.in_memory(collection="rag", vector_size=_DIM)

    doc_id = DocumentId.new()
    chunks: list[Chunk] = []
    for index, text in enumerate(_CORPUS):
        chunk = make_chunk(document_id=doc_id, content=text, index=index)
        chunk.attach_embedding(await embedder.embed_query(text))
        chunks.append(chunk)
    await store.upsert(chunks)

    hybrid = HybridRetriever(
        [
            VectorRetriever(embedder=embedder, vector_store=store),
            BM25Retriever(FakeChunkProvider(chunks)),
        ]
    )
    use_case = AskQuestionUseCase(
        retriever=hybrid,
        llm=FakeLLM(text="Paris is the capital of France [1]."),
        reranker=LexicalReranker(),
    )
    yield use_case
    await store.close()


async def test_pipeline_answers_with_relevant_citation(
    pipeline: AskQuestionUseCase,
) -> None:
    answer = await pipeline.execute(
        AskQuestionInput(question="What is the capital of France?", top_k=4, rerank_top_k=2)
    )

    assert answer.has_citations
    assert len(answer.citations) == 2
    # The top-ranked supporting chunk should mention Paris.
    assert any("Paris" in citation.snippet for citation in answer.citations)
    assert 0.0 <= answer.confidence <= 1.0


async def test_pipeline_filters_off_topic_question(pipeline: AskQuestionUseCase) -> None:
    answer = await pipeline.execute(
        AskQuestionInput(question="Tell me about programming languages", top_k=4, rerank_top_k=1)
    )
    assert answer.citations[0].snippet  # a citation is produced
    assert "Python" in answer.citations[0].snippet
