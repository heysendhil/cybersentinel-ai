"""Tests for P1-T03: FastAPI application foundation."""

from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.core.factory import create_app

EXPECTED_NAME = "CyberSentinel AI"
EXPECTED_DESCRIPTION = "Proactive Cybersecurity Threat Detection & Response Platform"


def make_client(**overrides) -> TestClient:
    return TestClient(create_app(Settings(**overrides)))


def test_main_exposes_app_with_metadata():
    # imported lazily so the isolated test environment is active when the app is built
    from app.main import app as main_app

    assert main_app.title == EXPECTED_NAME
    assert main_app.description == EXPECTED_DESCRIPTION


def test_openapi_generation():
    response = make_client().get("/openapi.json")
    assert response.status_code == 200
    schema = response.json()
    assert schema["info"]["title"] == EXPECTED_NAME
    assert schema["info"]["description"] == EXPECTED_DESCRIPTION
    assert "/health" in schema["paths"]
    assert "/ready" in schema["paths"]


def test_probe_endpoints_are_unversioned():
    client = make_client()
    assert client.get("/health").status_code == 200
    assert client.get("/api/v1/health").status_code == 404


def test_unknown_route_returns_404():
    assert make_client().get("/api/v1/does-not-exist").status_code == 404


def test_cors_disabled_by_default():
    response = make_client().get("/health", headers={"Origin": "https://example.test"})
    assert "access-control-allow-origin" not in response.headers


def test_cors_allows_only_configured_origins():
    client = make_client(allowed_origins="https://soc.example.test, https://other.example.test")
    allowed = client.get("/health", headers={"Origin": "https://soc.example.test"})
    assert allowed.headers["access-control-allow-origin"] == "https://soc.example.test"
    denied = client.get("/health", headers={"Origin": "https://evil.example.test"})
    assert "access-control-allow-origin" not in denied.headers


def test_cors_origins_read_from_environment(monkeypatch):
    monkeypatch.setenv("ALLOWED_ORIGINS", "https://soc.example.test")
    get_settings.cache_clear()
    try:
        assert get_settings().cors_origins == ["https://soc.example.test"]
    finally:
        get_settings.cache_clear()
