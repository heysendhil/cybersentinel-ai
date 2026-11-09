"""Tests for P1-T04: centralized, typed, environment-driven configuration."""

import ast
import os
from pathlib import Path

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.config import Settings, get_settings
from app.core.factory import create_app

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
SECRET_NAME_MARKERS = ("password", "secret", "token", "api_key", "apikey", "private_key")
RESERVED_ENV_EXAMPLE_KEYS = {"JWT_SECRET_KEY", "LLM_PROVIDER", "LLM_API_KEY", "EMBEDDING_PROVIDER"}
VALID_PRODUCTION = {"app_env": "production", "db_password": "a-real-value-for-test-only"}


# ---------------------------------------------------------------- defaults


def test_default_configuration():
    s = Settings()
    assert s.app_name == "CyberSentinel AI"
    assert s.app_description == "Proactive Cybersecurity Threat Detection & Response Platform"
    assert s.app_env == "development"
    assert s.app_debug is False
    assert s.api_v1_prefix == "/api/v1"
    assert s.cors_origins == []
    assert s.log_level == "INFO"
    assert s.log_format == "json"
    assert (s.db_host, s.db_port, s.db_name, s.db_user) == ("localhost", 5432, "cybersentinel", "cybersentinel")
    assert s.db_password is None
    assert s.is_production is False


# ---------------------------------------------------------------- environment overrides


def test_environment_override(monkeypatch):
    monkeypatch.setenv("APP_NAME", "Custom Name")
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("APP_DEBUG", "true")
    monkeypatch.setenv("API_V1_PREFIX", "/api/v2")
    monkeypatch.setenv("ALLOWED_ORIGINS", "http://localhost:3000, https://soc.example.test")
    monkeypatch.setenv("LOG_LEVEL", "debug")
    monkeypatch.setenv("LOG_FORMAT", "TEXT")
    monkeypatch.setenv("DB_HOST", "db.internal")
    monkeypatch.setenv("DB_PORT", "6543")
    monkeypatch.setenv("DB_NAME", "other")
    monkeypatch.setenv("DB_USER", "svc")
    monkeypatch.setenv("DB_PASSWORD", "test-only-value")
    s = Settings()
    assert s.app_name == "Custom Name"
    assert s.app_env == "test"
    assert s.app_debug is True
    assert s.api_v1_prefix == "/api/v2"
    assert s.cors_origins == ["http://localhost:3000", "https://soc.example.test"]
    assert s.log_level == "DEBUG"
    assert s.log_format == "text"
    assert (s.db_host, s.db_port, s.db_name, s.db_user) == ("db.internal", 6543, "other", "svc")
    assert s.db_password.get_secret_value() == "test-only-value"


def test_explicit_values_take_precedence_over_environment(monkeypatch):
    monkeypatch.setenv("APP_ENV", "test")
    assert Settings(app_env="development").app_env == "development"


def test_environment_name_is_case_insensitive(monkeypatch):
    monkeypatch.setenv("APP_ENV", "TEST")
    assert Settings().app_env == "test"


def test_unrelated_environment_variables_are_ignored(monkeypatch):
    monkeypatch.setenv("SOME_UNRELATED_VARIABLE", "x")
    monkeypatch.setenv("DEBUG", "release")  # common shell variable; must not affect the app
    assert Settings().app_debug is False


# ---------------------------------------------------------------- invalid configuration


@pytest.mark.parametrize(
    "overrides",
    [
        {"app_env": "staging"},
        {"log_level": "VERBOSE"},
        {"log_format": "xml"},
        {"db_port": 0},
        {"db_port": 70000},
        {"db_port": "abc"},
        {"app_debug": "maybe"},
        {"app_name": ""},
        {"db_host": ""},
        {"api_v1_prefix": "api/v1"},
        {"api_v1_prefix": "/api/v1/"},
        {"api_v1_prefix": "/"},
        {"allowed_origins": "not-a-url"},
        {"allowed_origins": "http://ok.example.test, ftp://bad.example.test"},
        {"allowed_origins": "https://example.test/path"},
    ],
)
def test_invalid_configuration_is_rejected(overrides):
    with pytest.raises(ValidationError):
        Settings(**overrides)


def test_invalid_environment_variable_is_rejected(monkeypatch):
    monkeypatch.setenv("DB_PORT", "not-a-number")
    with pytest.raises(ValidationError):
        Settings()


def test_wildcard_origin_allowed_outside_production():
    assert Settings(allowed_origins="*").cors_origins == ["*"]


def test_valid_production_configuration():
    s = Settings(**VALID_PRODUCTION)
    assert s.is_production is True


@pytest.mark.parametrize(
    "overrides",
    [
        {"app_debug": True},
        {"allowed_origins": "*"},
        {"db_password": None},
        {"db_password": ""},
        {"db_password": "CHANGE_ME"},
    ],
)
def test_unsafe_production_configuration_is_rejected(overrides):
    with pytest.raises(ValidationError):
        Settings(**{**VALID_PRODUCTION, **overrides})


# ---------------------------------------------------------------- secrets


def test_secret_defaults_are_empty_and_masked():
    assert Settings().db_password is None
    s = Settings(db_password="top-secret-test-value")
    assert "top-secret-test-value" not in repr(s)
    assert "top-secret-test-value" not in str(s)
    assert "top-secret-test-value" not in s.model_dump_json()


def _string_literal(node: ast.AST | None) -> str | None:
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def _is_secret_name(name: str) -> bool:
    lowered = name.lower()
    return any(marker in lowered for marker in SECRET_NAME_MARKERS)


def test_no_hard_coded_secrets_in_source():
    offenders = []
    for path in sorted((BACKEND_DIR / "app").rglob("*.py")):
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            candidates: list[tuple[str, str | None]] = []
            if isinstance(node, ast.Assign):
                candidates = [(t.id, _string_literal(node.value)) for t in node.targets if isinstance(t, ast.Name)]
            elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                candidates = [(node.target.id, _string_literal(node.value))]
            elif isinstance(node, ast.keyword) and node.arg:
                candidates = [(node.arg, _string_literal(node.value))]
            for name, literal in candidates:
                if _is_secret_name(name) and literal not in (None, "", "CHANGE_ME"):
                    offenders.append(f"{path.relative_to(BACKEND_DIR)}: {name}")
    assert not offenders, f"Hard-coded secret-like values: {offenders}"


def _env_example_entries() -> dict[str, str]:
    entries = {}
    for raw in (REPO_ROOT / ".env.example").read_text().splitlines():
        line = raw.strip()
        if line and not line.startswith("#"):
            key, _, value = line.partition("=")
            entries[key] = value
    return entries


def test_env_example_secret_values_are_placeholders():
    for key, value in _env_example_entries().items():
        if _is_secret_name(key) or key.endswith("_KEY"):
            assert value in ("", "CHANGE_ME"), f"{key} must be a placeholder"


def test_env_files_are_git_ignored_but_example_is_not():
    lines = (REPO_ROOT / ".gitignore").read_text().splitlines()
    assert ".env" in lines
    assert ".env.*" in lines
    assert "!.env.example" in lines


def test_env_example_matches_settings_and_loads(monkeypatch):
    entries = _env_example_entries()
    # every documented variable is either read by Settings or explicitly reserved for later tasks
    known = {name.upper() for name in Settings.model_fields}
    unknown = set(entries) - known - RESERVED_ENV_EXAMPLE_KEYS
    assert not unknown, f".env.example has variables Settings does not read: {unknown}"

    for key, value in entries.items():
        monkeypatch.setenv(key, value)
    assert Settings().app_env == "development"  # example is valid for local development

    monkeypatch.setenv("APP_ENV", "production")
    with pytest.raises(ValidationError):  # placeholder password must not pass in production
        Settings()


# ---------------------------------------------------------------- injection and isolation


def test_settings_are_injected_into_application():
    settings = Settings(app_name="Injected", app_debug=True)
    app = create_app(settings)
    assert app.state.settings is settings
    assert app.title == "Injected"
    # Starlette debug mode would return tracebacks to clients, so app_debug never enables it.
    assert app.debug is False


def test_get_settings_dependency_can_be_overridden():
    app = FastAPI()

    @app.get("/name")
    def read_name(settings: Settings = Depends(get_settings)) -> dict[str, str]:
        return {"name": settings.app_name}

    app.dependency_overrides[get_settings] = lambda: Settings(app_name="Overridden")
    assert TestClient(app).get("/name").json() == {"name": "Overridden"}


def test_get_settings_is_cached(monkeypatch):
    assert get_settings() is get_settings()


def test_isolation_part_1_environment_changes(monkeypatch):
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("LOG_LEVEL", "ERROR")
    assert get_settings().app_env == "test"  # populates the cache


def test_isolation_part_2_no_leakage_from_previous_test(config_env_vars):
    assert not [name for name in config_env_vars if name in os.environ]
    s = get_settings()
    assert s.app_env == "development"
    assert s.log_level == "INFO"
