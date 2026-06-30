"""Admin endpoints: maintenance operations."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from eka.api.container import Container
from eka.api.deps import get_container, rate_limit, require_api_key

router = APIRouter(tags=["admin"], dependencies=[Depends(require_api_key), Depends(rate_limit)])


class ReindexResponse(BaseModel):
    status: str


@router.post("/reindex", response_model=ReindexResponse, summary="Rebuild the lexical index")
async def reindex(container: Container = Depends(get_container)) -> ReindexResponse:
    """Rebuild the BM25 lexical index from the document repository."""
    await container.refresh_search_index()
    return ReindexResponse(status="ok")


__all__ = ["router"]
