"""FastAPI application factory.

The factory pattern keeps the app free of import-time side effects, which makes
it trivial to instantiate with different settings/dependencies in tests and to
run multiple configurations side by side.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from eka import __version__
from eka.api.container import Container
from eka.api.errors import register_exception_handlers
from eka.api.middleware import RequestContextMiddleware
from eka.api.routers import (
    admin_router,
    ask_router,
    documents_router,
    health_router,
    metrics_router,
)
from eka.core.config import Settings, get_settings
from eka.core.logging import configure_logging, get_logger


def create_app(settings: Settings | None = None, container: Container | None = None) -> FastAPI:
    """Build and configure a :class:`FastAPI` application.

    Args:
        settings: Optional settings override. Defaults to the cached settings.
        container: Optional pre-built composition root. Defaults to one built
            from settings (production). Tests inject an in-memory container.

    Returns:
        A fully configured FastAPI application.
    """
    settings = settings or get_settings()
    configure_logging(level=str(settings.log_level), json_logs=settings.log_json)
    logger = get_logger("eka.api")
    container = container or Container.from_settings(settings)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        logger.info(
            "application_startup", environment=str(settings.environment), version=__version__
        )
        await container.startup()
        yield
        await container.shutdown()
        logger.info("application_shutdown")

    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        description="Production-grade Retrieval-Augmented Generation platform.",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url=f"{settings.api_prefix}/openapi.json",
        lifespan=lifespan,
    )

    # Middleware (executed bottom-up: CORS wraps the request-context layer).
    app.add_middleware(RequestContextMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    # Health probes live at the root (stable paths for orchestrators); the
    # functional API is versioned under the configured prefix.
    app.include_router(health_router)
    app.include_router(metrics_router)
    app.include_router(ask_router, prefix=settings.api_prefix)
    app.include_router(documents_router, prefix=settings.api_prefix)
    app.include_router(admin_router, prefix=settings.api_prefix)

    app.state.settings = settings
    app.state.container = container

    return app


__all__ = ["create_app"]
