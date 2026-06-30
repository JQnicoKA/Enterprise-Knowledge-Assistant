"""Prometheus metrics endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Response

from eka.observability import CONTENT_TYPE_LATEST, render_metrics

router = APIRouter(tags=["monitoring"])


@router.get("/metrics", summary="Prometheus metrics", include_in_schema=False)
async def metrics() -> Response:
    """Expose metrics in the Prometheus text exposition format."""
    return Response(content=render_metrics(), media_type=CONTENT_TYPE_LATEST)


__all__ = ["router"]
