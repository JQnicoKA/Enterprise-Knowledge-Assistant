"""Structured logging configuration based on ``structlog``.

In production we emit JSON (one event per line) so logs are trivially ingested
by Loki/ELK/Datadog. In local development we render a colorised, human-friendly
console output. A ``contextvars``-backed binding lets the request id (set by the
API middleware) appear automatically on every log line of a request.
"""

from __future__ import annotations

import logging
import sys
from typing import Any

import structlog
from structlog.contextvars import merge_contextvars
from structlog.types import Processor

_CONFIGURED = False


def configure_logging(*, level: str = "INFO", json_logs: bool = True) -> None:
    """Configure ``structlog`` and the stdlib logging bridge.

    Args:
        level: Minimum log level name (e.g. ``"INFO"``).
        json_logs: Emit JSON when ``True``, colourful console output otherwise.

    The function is idempotent: repeated calls reconfigure cleanly, which is
    convenient for tests.
    """
    global _CONFIGURED

    shared_processors: list[Processor] = [
        merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]

    renderer: Processor = (
        structlog.processors.JSONRenderer()
        if json_logs
        else structlog.dev.ConsoleRenderer(colors=sys.stderr.isatty())
    )

    structlog.configure(
        processors=[*shared_processors, renderer],
        wrapper_class=structlog.make_filtering_bound_logger(
            logging.getLevelNamesMapping()[level.upper()]
        ),
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )

    # Route stdlib logging (uvicorn, sqlalchemy, ...) through structlog so the
    # whole process produces a single, consistent log stream.
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=level.upper(),
        force=True,
    )
    for noisy in ("uvicorn.access",):
        logging.getLogger(noisy).handlers.clear()
        logging.getLogger(noisy).propagate = True

    _CONFIGURED = True


def get_logger(name: str | None = None, **initial_values: Any) -> structlog.stdlib.BoundLogger:
    """Return a bound structlog logger.

    If logging has not been configured yet, a sane default configuration is
    applied so importing modules can log safely.
    """
    if not _CONFIGURED:
        configure_logging()
    logger: structlog.stdlib.BoundLogger = structlog.get_logger()
    if name:
        logger = logger.bind(logger=name)
    if initial_values:
        logger = logger.bind(**initial_values)
    return logger


__all__ = ["configure_logging", "get_logger"]
