"""Unit tests for the AskQuestionUseCase, exercised entirely with fakes."""

from __future__ import annotations

import pytest

from eka.application.dto import AskQuestionInput
from eka.application.prompts import NO_CONTEXT_ANSWER, RAG_SYSTEM_PROMPT
from eka.application.use_cases import AskQuestionUseCase
from eka.infrastructure.cache import InMemoryCache
from tests.support.factories import make_scored_chunk
from tests.support.fakes import FakeLLM, FakeReranker, FakeRetriever


@pytest.mark.unit
async def test_happy_path_produces_cited_answer() -> None:
    retriever = FakeRetriever(
        [
            make_scored_chunk(content="Paris is the capital of France.", score=0.9),
            make_scored_chunk(content="France is in Europe.", score=0.8),
        ]
    )
    llm = FakeLLM(text="Paris [1].", model="fake-1")
    use_case = AskQuestionUseCase(retriever=retriever, llm=llm)

    answer = await use_case.execute(AskQuestionInput(question="What is the capital of France?"))

    assert answer.text == "Paris [1]."
    assert answer.model == "fake-1"
    assert answer.has_citations
    assert len(answer.citations) == 2
    assert 0.0 <= answer.confidence <= 1.0
    assert answer.latency_ms >= 0
    assert answer.usage is not None
    # The LLM received the system prompt and the question in the user prompt.
    assert llm.last_system == RAG_SYSTEM_PROMPT
    assert "capital of France" in (llm.last_prompt or "")


@pytest.mark.unit
async def test_no_candidates_returns_fallback() -> None:
    use_case = AskQuestionUseCase(retriever=FakeRetriever([]), llm=FakeLLM())

    answer = await use_case.execute(AskQuestionInput(question="anything?"))

    assert answer.text == NO_CONTEXT_ANSWER
    assert answer.has_citations is False
    assert answer.confidence == 0.0
    assert answer.model == "none"


@pytest.mark.unit
async def test_reranker_is_applied_and_limits_results() -> None:
    candidates = [make_scored_chunk(content=f"chunk {i}", score=0.1 * i) for i in range(5)]
    retriever = FakeRetriever(candidates)
    reranker = FakeReranker()
    llm = FakeLLM()
    use_case = AskQuestionUseCase(retriever=retriever, llm=llm, reranker=reranker)

    answer = await use_case.execute(AskQuestionInput(question="q", top_k=5, rerank_top_k=2))

    assert reranker.called is True
    # final_k = rerank_top_k = 2 citations kept
    assert len(answer.citations) == 2


@pytest.mark.unit
async def test_query_parameters_are_forwarded_to_retriever() -> None:
    retriever = FakeRetriever([make_scored_chunk()])
    use_case = AskQuestionUseCase(retriever=retriever, llm=FakeLLM())

    await use_case.execute(AskQuestionInput(question="q", top_k=7, filters={"tag": "policy"}))

    assert retriever.last_query is not None
    assert retriever.last_query.top_k == 7
    assert retriever.last_query.filters == {"tag": "policy"}


@pytest.mark.unit
async def test_answer_is_cached_and_served_from_cache() -> None:
    cache = InMemoryCache()
    retriever = FakeRetriever([make_scored_chunk(content="Paris.", score=0.9)])
    first = AskQuestionUseCase(retriever=retriever, llm=FakeLLM(text="Paris [1]."), cache=cache)

    answer = await first.execute(AskQuestionInput(question="capital of France?"))
    assert answer.text == "Paris [1]."

    # A fresh use case whose retriever returns nothing must still serve the
    # cached answer for the identical question.
    second = AskQuestionUseCase(retriever=FakeRetriever([]), llm=FakeLLM(text="other"), cache=cache)
    cached = await second.execute(AskQuestionInput(question="capital of France?"))
    assert cached.text == "Paris [1]."
    assert [c.marker for c in cached.citations] == [c.marker for c in answer.citations]


@pytest.mark.unit
async def test_hallucinated_citation_marker_does_not_break_answer() -> None:
    retriever = FakeRetriever([make_scored_chunk(content="Paris.", score=0.9)])
    # LLM cites [5] though only one source exists.
    use_case = AskQuestionUseCase(retriever=retriever, llm=FakeLLM(text="Paris [5]."))

    answer = await use_case.execute(AskQuestionInput(question="capital?", top_k=1))

    assert answer.text == "Paris [5]."
    assert len(answer.citations) == 1
