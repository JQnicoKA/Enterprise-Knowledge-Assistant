"""Application configuration.

Configuration follows the `12-factor <https://12factor.net/config>`_ approach:
every setting is read from the environment (optionally from a local ``.env``
file) and validated at startup so the application *fails fast* on a bad config.

Settings are grouped into nested models and exposed through a single
:class:`Settings` object. Nested values use a double-underscore delimiter, e.g.::

    EKA_POSTGRES__HOST=db
    EKA_POSTGRES__PORT=5432
    EKA_LLM__PROVIDER=openai
"""

from __future__ import annotations

from enum import StrEnum
from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_PREFIX = "EKA_"


class Environment(StrEnum):
    """Deployment environment."""

    LOCAL = "local"
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"
    TEST = "test"


class LogLevel(StrEnum):
    """Supported logging levels."""

    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class _Base(BaseSettings):
    """Shared base enabling consistent env parsing for nested models."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_nested_delimiter="__",
        extra="ignore",
        case_sensitive=False,
    )


class PostgresSettings(_Base):
    """PostgreSQL connection settings (used from step 3 onward)."""

    model_config = SettingsConfigDict(env_prefix=f"{ENV_PREFIX}POSTGRES__")

    host: str = "localhost"
    port: int = 5432
    user: str = "eka"
    password: SecretStr = SecretStr("eka")
    database: str = "eka"
    pool_size: int = Field(default=10, ge=1, le=100)
    max_overflow: int = Field(default=20, ge=0, le=100)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def dsn(self) -> str:
        """Async SQLAlchemy DSN."""
        return (
            f"postgresql+asyncpg://{self.user}:{self.password.get_secret_value()}"
            f"@{self.host}:{self.port}/{self.database}"
        )


class RedisSettings(_Base):
    """Redis cache settings (used from step 3 onward)."""

    model_config = SettingsConfigDict(env_prefix=f"{ENV_PREFIX}REDIS__")

    host: str = "localhost"
    port: int = 6379
    db: int = Field(default=0, ge=0, le=15)
    password: SecretStr | None = None
    ttl_seconds: int = Field(default=3600, ge=0)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def dsn(self) -> str:
        """Redis connection URL."""
        auth = f":{self.password.get_secret_value()}@" if self.password else ""
        return f"redis://{auth}{self.host}:{self.port}/{self.db}"


class QdrantSettings(_Base):
    """Qdrant vector database settings (used from step 5 onward)."""

    model_config = SettingsConfigDict(env_prefix=f"{ENV_PREFIX}QDRANT__")

    host: str = "localhost"
    port: int = 6333
    grpc_port: int = 6334
    prefer_grpc: bool = False
    api_key: SecretStr | None = None
    collection: str = "eka_documents"

    @computed_field  # type: ignore[prop-decorator]
    @property
    def url(self) -> str:
        """Qdrant HTTP endpoint."""
        return f"http://{self.host}:{self.port}"


class LLMSettings(_Base):
    """LLM provider settings (used from step 7 onward)."""

    model_config = SettingsConfigDict(env_prefix=f"{ENV_PREFIX}LLM__")

    provider: Literal["openai", "ollama", "anthropic", "extractive"] = "extractive"
    model: str = "gpt-4o-mini"
    embedding_provider: Literal["hashing", "sentence_transformer"] = "hashing"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_dimension: int = Field(default=256, ge=1)
    openai_api_key: SecretStr | None = None
    anthropic_api_key: SecretStr | None = None
    ollama_base_url: str = "http://localhost:11434"
    temperature: float = Field(default=0.0, ge=0.0, le=2.0)
    max_tokens: int = Field(default=1024, ge=1)
    request_timeout_seconds: int = Field(default=60, ge=1)


class SecuritySettings(_Base):
    """API security settings.

    When ``api_keys`` is empty, authentication is disabled (convenient locally).
    When ``rate_limit_per_minute`` is 0, rate limiting is disabled.
    """

    model_config = SettingsConfigDict(env_prefix=f"{ENV_PREFIX}SECURITY__")

    api_keys: list[str] = Field(default_factory=list)
    rate_limit_per_minute: int = Field(default=0, ge=0)


class Settings(_Base):
    """Root application settings."""

    model_config = SettingsConfigDict(
        env_prefix=ENV_PREFIX,
        env_file=".env",
        env_file_encoding="utf-8",
        env_nested_delimiter="__",
        extra="ignore",
        case_sensitive=False,
    )

    # --- Application -------------------------------------------------------
    app_name: str = "Enterprise Knowledge Assistant"
    environment: Environment = Environment.LOCAL
    debug: bool = False
    log_level: LogLevel = LogLevel.INFO
    log_json: bool = True
    api_prefix: str = "/api/v1"
    cors_origins: list[str] = Field(default_factory=lambda: ["*"])

    # --- Nested groups ----------------------------------------------------
    postgres: PostgresSettings = Field(default_factory=PostgresSettings)
    redis: RedisSettings = Field(default_factory=RedisSettings)
    qdrant: QdrantSettings = Field(default_factory=QdrantSettings)
    llm: LLMSettings = Field(default_factory=LLMSettings)
    security: SecuritySettings = Field(default_factory=SecuritySettings)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def is_production(self) -> bool:
        """Whether the app runs in a production-like environment."""
        return self.environment in (Environment.PRODUCTION, Environment.STAGING)


@lru_cache
def get_settings() -> Settings:
    """Return a cached :class:`Settings` instance.

    The cache guarantees the environment is parsed only once per process.
    Call ``get_settings.cache_clear()`` in tests to force a reload.
    """
    return Settings()
