"""API routers."""

from __future__ import annotations

from eka.api.routers.admin import router as admin_router
from eka.api.routers.ask import router as ask_router
from eka.api.routers.documents import router as documents_router
from eka.api.routers.health import router as health_router
from eka.api.routers.metrics import router as metrics_router

__all__ = [
    "admin_router",
    "ask_router",
    "documents_router",
    "health_router",
    "metrics_router",
]
