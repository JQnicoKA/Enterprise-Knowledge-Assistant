"""HTTP middleware: request correlation and structured access logging."""

from __future__ import annotations

import time
import uuid

import structlog
from starlette.requests import Request
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from eka.core.logging import get_logger
from eka.observability import observe_http_request

REQUEST_ID_HEADER = "X-Request-ID"
RESPONSE_TIME_HEADER = "X-Response-Time-ms"

_logger = get_logger("eka.access")


class RequestContextMiddleware:
    """Attach a request id and emit one structured access-log line per request.

    The request id is taken from the incoming ``X-Request-ID`` header when
    present (useful for distributed tracing) or generated otherwise. It is bound
    to the structlog contextvars so every log line during the request carries it,
    and echoed back in the response headers.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request = Request(scope, receive=receive)
        request_id = request.headers.get(REQUEST_ID_HEADER) or uuid.uuid4().hex

        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(request_id=request_id)

        start = time.perf_counter()
        status_code = 500

        async def send_wrapper(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = int(message["status"])
                elapsed_ms = (time.perf_counter() - start) * 1000
                headers: list[tuple[bytes, bytes]] = list(message.get("headers", []))
                headers.append((REQUEST_ID_HEADER.encode(), request_id.encode()))
                headers.append((RESPONSE_TIME_HEADER.encode(), f"{elapsed_ms:.2f}".encode()))
                message["headers"] = headers
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        finally:
            elapsed = time.perf_counter() - start
            # Use the matched route template (not the raw path) to bound label
            # cardinality; unmatched requests (404s) collapse to "unmatched".
            route = scope.get("route")
            path = (
                getattr(route, "path_format", None) or getattr(route, "path", None) or "unmatched"
            )
            observe_http_request(request.method, path, status_code, elapsed)
            _logger.info(
                "http_request",
                method=request.method,
                path=request.url.path,
                status_code=status_code,
                duration_ms=round(elapsed * 1000, 2),
                client=request.client.host if request.client else None,
            )
            structlog.contextvars.clear_contextvars()


__all__ = ["REQUEST_ID_HEADER", "RESPONSE_TIME_HEADER", "RequestContextMiddleware"]
