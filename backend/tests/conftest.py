"""Shared test fixtures.

`app` and `started_client` are the reusable building blocks for HTTP-level tests across the suite:
use `app` when you need the FastAPI instance itself (e.g. to poke `app.state`), and `started_client`
when you need a client with the lifespan already run (startup complete, as in a real process).
"""

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.core.factory import create_app
from app.core.logging_config import reset_logging
from app.db.session import get_engine

# Every environment variable the settings object reads (or that .env.example documents).
CONFIG_ENV_VARS = [
    "APP_NAME",
    "APP_DESCRIPTION",
    "APP_VERSION",
    "APP_ENV",
    "APP_DEBUG",
    "API_V1_PREFIX",
    "MAX_REQUEST_BODY_BYTES",
    "ALLOWED_ORIGINS",
    "LOG_LEVEL",
    "LOG_FORMAT",
    "DB_HOST",
    "DB_PORT",
    "DB_NAME",
    "DB_USER",
    "DB_PASSWORD",
]


@pytest.fixture
def config_env_vars() -> list[str]:
    return CONFIG_ENV_VARS


def _reset_engine_cache() -> None:
    """Dispose and clear the shared engine's cache (app/db/session.py's get_engine()), without
    creating one if none exists yet — cache_info().currsize is checked rather than just calling
    get_engine(), which would build an engine as a side effect of merely checking.
    """
    if get_engine.cache_info().currsize:
        get_engine().dispose()
    get_engine.cache_clear()


@pytest.fixture(autouse=True)
def isolated_config_environment(monkeypatch):
    """Give every test a clean configuration, logging and database-engine state, regardless of the
    developer's shell or a previous test's DB_* settings."""
    for name in CONFIG_ENV_VARS:
        monkeypatch.delenv(name, raising=False)
    get_settings.cache_clear()
    reset_logging()
    _reset_engine_cache()
    yield
    get_settings.cache_clear()
    reset_logging()
    _reset_engine_cache()


@pytest.fixture
def app():
    """A freshly built application with default settings. The lifespan has not run yet."""
    return create_app(Settings())


@pytest.fixture
def started_client(app):
    """A TestClient with the application lifespan running (startup complete), closed on teardown."""
    with TestClient(app) as client:
        yield client
