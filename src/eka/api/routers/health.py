"""Health endpoints: liveness and readiness probes.

* ``GET /health``       -- liveness: the process is up and serving.
* ``GET /health/ready`` -- readiness: backing dependencies are reachable.
  Returns HTTP 503 when any dependency is down so orchestrators stop routing.
"""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Response, status

from eka import __version__
from eka.api.container import Container
from eka.api.deps import get_container, get_settings
from eka.api.schemas import ComponentStatus, HealthResponse
from eka.core.config import Settings

router = APIRouter(tags=["health"])


def _build(
    settings: Settings,
    overall: ComponentStatus,
    checks: dict[str, ComponentStatus] | None = None,
) -> HealthResponse:
    return HealthResponse(
        status=overall,
        service=settings.app_name,
        version=__version__,
        environment=str(settings.environment),
        timestamp=datetime.now(UTC),
        checks=checks or {},
    )


@router.get("/health", response_model=HealthResponse, summary="Liveness probe")
async def health(settings: Settings = Depends(get_settings)) -> HealthResponse:
    """Return ``ok`` as long as the process can serve requests."""
    return _build(settings, ComponentStatus.OK)


@router.get("/health/ready", response_model=HealthResponse, summary="Readiness probe")
async def readiness(
    response: Response, container: Container = Depends(get_container)
) -> HealthResponse:
    """Return per-dependency readiness; HTTP 503 if anything is down."""
    checks = await container.health()
    ready = all(s == ComponentStatus.OK for s in checks.values())
    overall = ComponentStatus.OK if ready else ComponentStatus.DOWN
    if not ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return _build(container.settings, overall, checks)


__all__ = ["router"]
