"""Unit tests for the loader registry (composite dispatch)."""

from __future__ import annotations

import pytest

from eka.core.exceptions import ValidationError
from eka.domain.ingestion.models import LoadRequest
from eka.domain.value_objects import SourceType
from eka.infrastructure.loaders import LoaderRegistry


@pytest.mark.unit
def test_default_registry_supports_all_source_types() -> None:
    registry = LoaderRegistry.default()
    for source_type in SourceType:
        assert registry.supports(source_type)


@pytest.mark.unit
async def test_registry_dispatches_to_matching_loader() -> None:
    registry = LoaderRegistry.default()
    [raw] = await registry.load(
        LoadRequest(source_type=SourceType.MARKDOWN, data=b"# Hi", filename="a.md")
    )
    assert raw.source_type == SourceType.MARKDOWN


@pytest.mark.unit
async def test_registry_raises_for_unsupported_type() -> None:
    registry = LoaderRegistry([])  # no loaders registered
    assert registry.supports(SourceType.PDF) is False
    with pytest.raises(ValidationError):
        await registry.load(LoadRequest(source_type=SourceType.PDF, data=b"x"))
