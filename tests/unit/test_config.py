"""Unit tests for the configuration layer."""

from __future__ import annotations

import pytest

from eka.core.config import Environment, Settings, get_settings


@pytest.mark.unit
def test_defaults_are_local() -> None:
    settings = Settings()
    assert settings.environment == Environment.LOCAL
    assert settings.is_production is False
    assert settings.api_prefix == "/api/v1"


@pytest.mark.unit
def test_nested_env_override(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EKA_ENVIRONMENT", "production")
    monkeypatch.setenv("EKA_POSTGRES__HOST", "db.internal")
    monkeypatch.setenv("EKA_POSTGRES__PORT", "6543")
    monkeypatch.setenv("EKA_LLM__PROVIDER", "ollama")

    settings = Settings()

    assert settings.is_production is True
    assert settings.postgres.host == "db.internal"
    assert settings.postgres.port == 6543
    assert settings.llm.provider == "ollama"


@pytest.mark.unit
def test_secret_not_leaked_in_repr() -> None:
    settings = Settings()
    assert "eka" not in repr(settings.postgres.password)
    assert settings.postgres.password.get_secret_value() == "eka"


@pytest.mark.unit
def test_dsn_construction() -> None:
    settings = Settings()
    assert settings.postgres.dsn.startswith("postgresql+asyncpg://")
    assert settings.redis.dsn.startswith("redis://")
    assert settings.qdrant.url.startswith("http://")


@pytest.mark.unit
def test_get_settings_is_cached() -> None:
    get_settings.cache_clear()
    assert get_settings() is get_settings()
    get_settings.cache_clear()
