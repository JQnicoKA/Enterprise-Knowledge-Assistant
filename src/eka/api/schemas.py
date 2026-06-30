"""Shared API schemas (Pydantic models) used across routers."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ComponentStatus(StrEnum):
    """Health status of an individual component or the service as a whole."""

    OK = "ok"
    DEGRADED = "degraded"
    DOWN = "down"


class HealthResponse(BaseModel):
    """Liveness/readiness payload returned by the health endpoints."""

    model_config = ConfigDict(use_enum_values=True)

    status: ComponentStatus = Field(description="Overall service status.")
    service: str = Field(description="Service name.")
    version: str = Field(description="Running service version.")
    environment: str = Field(description="Deployment environment.")
    timestamp: datetime = Field(description="UTC time the check was produced.")
    checks: dict[str, ComponentStatus] = Field(
        default_factory=dict,
        description="Per-dependency status (empty until dependencies are wired).",
    )


class ErrorResponse(BaseModel):
    """Standardised error envelope returned for every failed request."""

    code: str = Field(description="Stable machine-readable error code.")
    message: str = Field(description="Human-readable error description.")
    details: dict[str, Any] = Field(default_factory=dict, description="Structured context.")
    request_id: str | None = Field(default=None, description="Correlation id for tracing.")


__all__ = ["ComponentStatus", "ErrorResponse", "HealthResponse"]
