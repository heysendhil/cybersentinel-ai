"""Tests for P1-T07: health and readiness endpoints."""

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.config import Settings
from app.core.factory import create_app
from app.core.logging_config import configure_logging, reset_logging
from app.schemas.health import HealthResponse, ReadinessResponse

# `app` and `started_client` come from conftest.py (shared, reusable fixtures).

EXPECTED_CHECKS = {"startup", "configuration", "logging", "database"}


@pytest.fixture(autouse=True)
def database_connection_ok(monkeypatch):
    """This file is about the readiness *contract*, not real PostgreSQL behavior — real connectivity
    is covered by tests/test_database_connection.py (unit) and tests/integration/ (live Postgres).
    Stubbed "up" by default so a test asserting "fully ready" or isolating one other check's failure
    doesn't depend on a real database being reachable on the machine running pytest. Tests that want
    the "database down" path override this explicitly (see test_ready_reports_database_unavailable).
    """
    monkeypatch.setattr("app.services.readiness.check_database_connection", lambda settings: True)


# ---------------------------------------------------------------- /health


def test_health_returns_expected_response(app):
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "CyberSentinel AI"}


def test_health_body_matches_the_frontend_contract(app):
    # The frontend (frontend/src/lib/api/health.test.ts) parses this exact literal.
    assert TestClient(app).get("/health").json() == {"status": "ok", "service": "CyberSentinel AI"}


def test_health_response_matches_schema(app):
    parsed = HealthResponse.model_validate(TestClient(app).get("/health").json())
    assert parsed.status == "ok"
    assert parsed.service == "CyberSentinel AI"


def test_health_reports_configured_service_name():
    client = TestClient(create_app(Settings(app_name="Custom Service")))
    assert client.get("/health").json()["service"] == "Custom Service"


def test_health_is_liveness_only_and_needs_no_startup(app):
    # No lifespan is running here: the process answering is all /health claims.
    assert TestClient(app).get("/health").status_code == 200


def test_health_headers(app):
    response = TestClient(app).get("/health", headers={"X-Request-ID": "probe-1"})
    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["X-Request-ID"] == "probe-1"


def test_health_makes_no_dependency_claims(app):
    body = TestClient(app).get("/health").json()
    assert set(body) == {"status", "service"}
    assert "database" not in str(body).lower()


def test_health_is_not_versioned_or_writable(app):
    client = TestClient(app)
    assert client.get("/api/v1/health").status_code == 404
    assert client.post("/health").status_code == 405


# ---------------------------------------------------------------- /health from the browser (CORS)

FRONTEND_ORIGIN = "http://localhost:3000"


def test_health_is_readable_from_the_configured_frontend_origin():
    client = TestClient(create_app(Settings(allowed_origins=FRONTEND_ORIGIN)))
    response = client.get("/health", headers={"Origin": FRONTEND_ORIGIN, "Accept": "application/json"})
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == FRONTEND_ORIGIN
    assert "access-control-allow-credentials" not in response.headers  # the frontend sends no credentials


def test_health_is_not_readable_from_other_origins():
    client = TestClient(create_app(Settings(allowed_origins=FRONTEND_ORIGIN)))
    for origin in ("http://localhost:3001", "https://evil.example.test", "null"):
        response = client.get("/health", headers={"Origin": origin})
        assert response.status_code == 200  # the endpoint itself still answers...
        assert "access-control-allow-origin" not in response.headers  # ...but browsers cannot read it


def test_health_is_not_cross_origin_readable_by_default(app):
    response = TestClient(app).get("/health", headers={"Origin": FRONTEND_ORIGIN})
    assert "access-control-allow-origin" not in response.headers


# ---------------------------------------------------------------- /ready


def test_ready_returns_expected_response_after_startup(started_client):
    response = started_client.get("/ready")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "checks": {"startup": "ok", "configuration": "ok", "logging": "ok", "database": "ok"},
    }


def test_ready_response_matches_schema(started_client):
    parsed = ReadinessResponse.model_validate(started_client.get("/ready").json())
    assert parsed.status == "ready"
    assert set(parsed.checks) == EXPECTED_CHECKS
    assert set(parsed.checks.values()) == {"ok"}


def test_ready_makes_no_false_dependency_claims(started_client):
    # "database" is a real, implemented check (P2-T01); these others are not — they must stay absent
    # rather than be reported as healthy.
    response = started_client.get("/ready")
    assert set(response.json()["checks"]) == EXPECTED_CHECKS
    for unimplemented in ("redis", "llm", "vector", "threat"):
        assert unimplemented not in response.json()["checks"]


def test_ready_reports_database_unavailable_when_connection_fails(started_client, monkeypatch):
    # Overrides the file's autouse "database is up" stub to exercise the actual failure path: the
    # database is the only thing down, so it must be the only check reported as failed.
    monkeypatch.setattr("app.services.readiness.check_database_connection", lambda settings: False)
    response = started_client.get("/ready")
    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "not_ready"
    assert body["checks"]["database"] == "failed"
    assert body["checks"]["startup"] == "ok"
    assert body["checks"]["configuration"] == "ok"
    assert body["checks"]["logging"] == "ok"


def test_ready_headers(started_client):
    response = started_client.get("/ready", headers={"X-Request-ID": "probe-2"})
    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["X-Request-ID"] == "probe-2"


def test_ready_is_not_ready_before_startup_completes(app):
    response = TestClient(app).get("/ready")  # lifespan has not run
    assert response.status_code == 503
    body = ReadinessResponse.model_validate(response.json())
    assert body.status == "not_ready"
    assert body.checks["startup"] == "failed"
    assert body.checks["configuration"] == "ok"
    assert "error" not in response.json()  # readiness body, not the generic error envelope


def test_ready_is_not_ready_after_shutdown(app):
    with TestClient(app) as client:
        assert client.get("/ready").status_code == 200
    assert client.get("/ready").status_code == 503
    assert app.state.startup_complete is False


def test_ready_fails_when_logging_is_not_configured(started_client):
    reset_logging()
    response = started_client.get("/ready")
    assert response.status_code == 503
    assert response.json()["status"] == "not_ready"
    assert response.json()["checks"]["logging"] == "failed"
    configure_logging(Settings())
    assert started_client.get("/ready").status_code == 200


def test_ready_fails_when_configuration_is_missing(app, started_client):
    app.state.settings = None
    response = started_client.get("/ready")
    assert response.status_code == 503
    assert response.json()["checks"]["configuration"] == "failed"
    # Without settings there is nothing to connect with; the database check must not be attempted
    # (and must not crash) — it's reported failed as a direct consequence, not a separate probe.
    assert response.json()["checks"]["database"] == "failed"


def test_ready_does_not_expose_configuration_or_secrets():
    settings = Settings(db_password="hunter2-test-value", app_env="test")
    with TestClient(create_app(settings)) as client:
        text = client.get("/ready").text + client.get("/health").text
    assert "hunter2-test-value" not in text
    assert "test" not in client.get("/health").json().values()  # environment name is not reported


# ---------------------------------------------------------------- schemas


def test_health_schema_rejects_invalid_status():
    with pytest.raises(ValidationError):
        HealthResponse(status="down", service="x")
    with pytest.raises(ValidationError):
        HealthResponse(status="ok")


@pytest.mark.parametrize(
    "payload",
    [
        {"status": "maybe", "checks": {}},
        {"status": "ready", "checks": {"startup": "healthy"}},
        {"status": "ready"},
    ],
)
def test_readiness_schema_rejects_invalid_payloads(payload):
    with pytest.raises(ValidationError):
        ReadinessResponse.model_validate(payload)


def test_openapi_documents_both_endpoints(app):
    schema = TestClient(app).get("/openapi.json").json()
    assert "/health" in schema["paths"] and "/ready" in schema["paths"]
    assert "/api/v1/health" not in schema["paths"]
    ready = schema["paths"]["/ready"]["get"]["responses"]
    assert ready["200"]["content"]["application/json"]["schema"]["$ref"].endswith("/ReadinessResponse")
    assert ready["503"]["content"]["application/json"]["schema"]["$ref"].endswith("/ReadinessResponse")
    health = schema["paths"]["/health"]["get"]["responses"]
    assert health["200"]["content"]["application/json"]["schema"]["$ref"].endswith("/HealthResponse")
    assert {"HealthResponse", "ReadinessResponse"} <= set(schema["components"]["schemas"])


# ---------------------------------------------------------------- application startup


def test_application_starts_and_stops_cleanly(app):
    assert app.state.startup_complete is False
    with TestClient(app):
        assert app.state.startup_complete is True
    assert app.state.startup_complete is False


def test_main_application_starts():
    from app.main import app as main_app  # imported lazily under the isolated test environment

    # The module-level app is built once per process; the isolation fixture removes its logging
    # handler between tests, so re-establish it (as process startup would) before checking readiness.
    configure_logging(main_app.state.settings)
    with TestClient(main_app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/ready").status_code == 200
