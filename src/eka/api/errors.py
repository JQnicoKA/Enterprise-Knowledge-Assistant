"""Centralised exception handling for the API layer.

Every error -- whether a domain :class:`EKAError`, a FastAPI validation error,
or an unexpected exception -- is converted to the same :class:`ErrorResponse`
envelope. This guarantees clients always receive a predictable JSON shape.
"""

from __future__ import annotations

import structlog
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from eka.api.middleware import REQUEST_ID_HEADER
from eka.api.schemas import ErrorResponse
from eka.core.exceptions import EKAError
from eka.core.logging import get_logger
from eka.observability import record_error

_logger = get_logger("eka.errors")


def _request_id(request: Request) -> str | None:
    return request.headers.get(REQUEST_ID_HEADER) or structlog.contextvars.get_contextvars().get(
        "request_id"
    )


def _envelope(
    *, code: str, message: str, request: Request, details: dict[str, object] | None = None
) -> dict[str, object]:
    return ErrorResponse(
        code=code,
        message=message,
        details=details or {},
        request_id=_request_id(request),
    ).model_dump()


def register_exception_handlers(app: FastAPI) -> None:
    """Register all exception handlers on the given application."""

    @app.exception_handler(EKAError)
    async def _handle_domain_error(request: Request, exc: EKAError) -> JSONResponse:
        _logger.warning("domain_error", code=exc.code, message=exc.message, details=exc.details)
        record_error(exc.code)
        return JSONResponse(
            status_code=exc.http_status,
            content=_envelope(
                code=exc.code, message=exc.message, request=request, details=exc.details
            ),
        )

    @app.exception_handler(RequestValidationError)
    async def _handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        # Keep only JSON-safe fields; pydantic's ``ctx`` may hold raw exceptions.
        errors = [
            {
                "type": err.get("type"),
                "loc": [str(part) for part in err.get("loc", ())],
                "msg": err.get("msg"),
            }
            for err in exc.errors()
        ]
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content=_envelope(
                code="validation_error",
                message="Request validation failed.",
                request=request,
                details={"errors": errors},
            ),
        )

    @app.exception_handler(Exception)
    async def _handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        _logger.error("unhandled_exception", error=str(exc), exc_info=exc)
        record_error("internal_error")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=_envelope(
                code="internal_error",
                message="An unexpected error occurred.",
                request=request,
            ),
        )


__all__ = ["register_exception_handlers"]
