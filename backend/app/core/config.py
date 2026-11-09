"""Centralized, typed, environment-driven application settings.

Values come from environment variables only (no .env file is read here).
Defaults are safe for local development; no secret has a default value.
"""

import re
from functools import lru_cache
from typing import Literal
from urllib.parse import quote_plus

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

Environment = Literal["development", "test", "production"]
LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
LogFormat = Literal["json", "text"]

_ORIGIN_PATTERN = re.compile(r"^https?://[A-Za-z0-9.-]+(:\d{1,5})?$")
_PLACEHOLDER_SECRET = "CHANGE_ME"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore", case_sensitive=False)

    # --- Application (env var = upper-cased field name, e.g. APP_ENV, APP_DEBUG) ---
    app_name: str = Field(default="CyberSentinel AI", min_length=1)
    app_description: str = "Proactive Cybersecurity Threat Detection & Response Platform"
    app_version: str = "0.0.0"
    app_env: Environment = "development"
    app_debug: bool = False
    api_v1_prefix: str = "/api/v1"

    # --- Request body size limit in bytes (SEC-09); larger bodies are rejected with 413. No figure is
    # given in the requirements; 1 MiB is a conservative default for a JSON API and is overridable. ---
    max_request_body_bytes: int = Field(default=1_048_576, ge=1)

    # --- CORS: comma-separated origins. Empty (default) disables CORS. ---
    allowed_origins: str = ""

    # --- Logging (consumed by the logging foundation in a later task) ---
    log_level: LogLevel = "INFO"
    log_format: LogFormat = "json"

    # --- Database (PostgreSQL) ---
    db_host: str = Field(default="localhost", min_length=1)
    db_port: int = Field(default=5432, ge=1, le=65535)
    db_name: str = Field(default="cybersentinel", min_length=1)
    db_user: str = Field(default="cybersentinel", min_length=1)
    db_password: SecretStr | None = None  # never given a default; supplied via environment

    @field_validator("app_env", "log_format", mode="before")
    @classmethod
    def _lowercase(cls, value: object) -> object:
        return value.strip().lower() if isinstance(value, str) else value

    @field_validator("log_level", mode="before")
    @classmethod
    def _uppercase(cls, value: object) -> object:
        return value.strip().upper() if isinstance(value, str) else value

    @field_validator("api_v1_prefix")
    @classmethod
    def _validate_prefix(cls, value: str) -> str:
        if not value.startswith("/") or value.endswith("/"):
            raise ValueError("api_v1_prefix must start with '/' and must not end with '/'")
        return value

    @field_validator("allowed_origins")
    @classmethod
    def _validate_origins(cls, value: str) -> str:
        for origin in _split_origins(value):
            if origin != "*" and not _ORIGIN_PATTERN.match(origin):
                raise ValueError(f"invalid CORS origin: {origin!r}")
        return value

    @model_validator(mode="after")
    def _validate_production(self) -> "Settings":
        if self.app_env != "production":
            return self
        if self.app_debug:
            raise ValueError("app_debug must be disabled in production")
        if "*" in self.cors_origins:
            raise ValueError("wildcard CORS origin is not allowed in production")
        password = self.db_password.get_secret_value() if self.db_password else ""
        if not password or password == _PLACEHOLDER_SECRET:
            raise ValueError("db_password must be set to a real value in production")
        return self

    @property
    def cors_origins(self) -> list[str]:
        return _split_origins(self.allowed_origins)

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def database_url(self) -> str:
        """SQLAlchemy connection URL for PostgreSQL.

        Driver: psycopg (psycopg3), chosen because it's the driver SQLAlchemy 2.x recommends for new
        projects — actively maintained, supports both sync and async use, and ships prebuilt wheels
        (psycopg[binary]) so the backend image needs no C compiler. Declared here, not consumed here:
        creating the actual SQLAlchemy engine is later work (P2-T02); this just assembles the URL from
        already-validated fields so the engine, and the plain-driver connectivity check in
        app/db/connection.py, have one shared, correct source of truth instead of duplicating it.

        User and password are percent-encoded (quote_plus) so special characters in a generated
        development password can't corrupt the URL.
        """
        password = self.db_password.get_secret_value() if self.db_password else ""
        user = quote_plus(self.db_user)
        password = quote_plus(password)
        return f"postgresql+psycopg://{user}:{password}@{self.db_host}:{self.db_port}/{self.db_name}"


def _split_origins(value: str) -> list[str]:
    return [origin.strip() for origin in value.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Cached settings for application use. Also usable as a FastAPI dependency."""
    return Settings()
