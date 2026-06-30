"""Ask endpoint: answer a question with the RAG pipeline."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from eka.api.container import Container
from eka.api.deps import get_container, rate_limit, require_api_key
from eka.api.models import AskRequest, AskResponse, to_ask_response
from eka.application.dto import AskQuestionInput
from eka.observability import record_question

router = APIRouter(tags=["rag"])


@router.post(
    "/ask",
    response_model=AskResponse,
    summary="Ask a question over the knowledge base",
    dependencies=[Depends(require_api_key), Depends(rate_limit)],
)
async def ask(payload: AskRequest, container: Container = Depends(get_container)) -> AskResponse:
    """Run retrieval + reranking + generation and return a cited answer."""
    record_question()
    answer = await container.ask_use_case.execute(
        AskQuestionInput(
            question=payload.question,
            top_k=payload.top_k,
            rerank_top_k=payload.rerank_top_k,
            filters=payload.filters,
        )
    )
    return to_ask_response(answer)


__all__ = ["router"]
