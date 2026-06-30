"""Portable column types.

``JSONColumn`` stores JSON as native ``JSONB`` on PostgreSQL (indexable, binary)
and falls back to the generic ``JSON`` type on other dialects such as SQLite,
keeping the same models usable in tests and production.
"""

from __future__ import annotations

from sqlalchemy import JSON
from sqlalchemy.dialects.postgresql import JSONB

JSONColumn = JSON().with_variant(JSONB(), "postgresql")

__all__ = ["JSONColumn"]
