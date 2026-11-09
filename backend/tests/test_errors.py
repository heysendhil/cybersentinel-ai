"""Tests for P1-T06: error handling foundation."""

import io
import json
import logging

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.core.config import Settings
from app.core.exceptions import (
    AppError,
    BadRequestError,
    ConflictError,
    ForbiddenError,
    InternalError,
    NotFoundError,
    ServiceUnavailableError,
    UnauthorizedError,
)
from app.core.factory import create_app
from app.core.logging_config import configure_logging

SECRET = "hunter2-test-value"
INTERNAL_PATH = "/Users/someone/project/app/db/connection.py"
LEAK_MARKERS = [SECRET, INTERNAL_PATH, "Traceback", "RuntimeError", "db.internal", 'File "']

APP_ERRORS = [
    (BadRequestError, 400, "bad_request"),
    (UnauthorizedError, 401, "unauthenticated"),
    (ForbiddenError, 403, "forbidden"),
    (NotFoundError, 404, "not_found"),
    (ConflictError, 409, "conflict"),
    (InternalError, 500, "internal_error"),
    (ServiceUnavailableError, 503, "service_unavailable"),
]


class Item(BaseModel):
    name: str
    count: int


def build_app(settings: Settings | None = None) -> FastAPI:
    app = create_app(settings or Settings())

    def make_raiser(error_class: type[AppError]):
        def raiser():
            raise error_class()

        return raiser

    for error_class, _, _ in APP_ERRORS:
        app.add_api_route(f"/_t/default/{error_class.__name__}", make_raiser(error_class))

    @app.get("/_t/custom-message")
    def custom_message():
        raise NotFoundError("Widget 42 was not found")

    @app.get("/_t/custom-5xx")
    def custom_5xx():
        raise ServiceUnavailableError(f"cannot reach db.internal password={SECRET}")

    @app.get("/_t/boom")
    def boom():
        raise RuntimeError(f"connect failed password={SECRET} in {INTERNAL_PATH} host db.internal")

    @app.get("/_t/chained")
    def chained():
        try:
            raise RuntimeError(f"password={SECRET}")
        except RuntimeError as cause:
            raise InternalError("wrapped") from cause

    @app.get("/_t/http-exception")
    def http_exception():
        raise HTTPException(status_code=400, detail=f"secret detail {INTERNAL_PATH}")

    @app.get("/_t/http-exception-500")
    def http_exception_500():
        raise HTTPException(status_code=500, detail=f"internal detail {SECRET}")

    @app.get("/_t/int/{value}")
    def int_path(value: int, limit: int):
        return {"value": value, "limit": limit}

    @app.post("/_t/items")
    def create_item(item: Item):
        return item

    @app.get("/_t/bad-response", response_model=Item)
    def bad_response():
        return {"unexpected": SECRET}

    return app


@pytest.fixture
def client() -> TestClient:
    # raise_server_exceptions=False so the client sees what a real caller sees.
    return TestClient(build_app(), raise_server_exceptions=False)


def assert_envelope(response, status: int, code: str) -> dict:
    assert response.status_code == status
    assert response.headers["content-type"].startswith("application/json")
    body = response.json()
    assert list(body) == ["error"]
    error = body["error"]
    assert error["code"] == code
    assert isinstance(error["message"], str) and error["message"]
    assert error["request_id"] == response.headers["X-Request-ID"]
    return error


def assert_no_leaks(response) -> None:
    for marker in LEAK_MARKERS:
        assert marker not in response.text, f"leaked {marker!r}"


# ---------------------------------------------------------------- expected application errors


@pytest.mark.parametrize(("error_class", "status", "code"), APP_ERRORS)
def test_app_errors_map_to_status_and_code(client, error_class, status, code):
    response = client.get(f"/_t/default/{error_class.__name__}")
    error = assert_envelope(response, status, code)
    assert error["message"] == error_class.default_message
    assert "details" not in error


def test_app_error_client_message_is_returned_for_4xx(client):
    error = assert_envelope(client.get("/_t/custom-message"), 404, "not_found")
    assert error["message"] == "Widget 42 was not found"


def test_app_error_custom_message_is_hidden_for_5xx(client):
    response = client.get("/_t/custom-5xx")
    error = assert_envelope(response, 503, "service_unavailable")
    assert error["message"] == ServiceUnavailableError.default_message
    assert_no_leaks(response)


def test_app_error_hierarchy_and_defaults():
    assert all(issubclass(cls, AppError) for cls, _, _ in APP_ERRORS)
    assert AppError().status_code == 500
    assert NotFoundError("x").message == "x"
    assert str(NotFoundError()) == NotFoundError.default_message


def test_chained_cause_is_not_returned(client):
    response = client.get("/_t/chained")
    assert_envelope(response, 500, "internal_error")
    assert_no_leaks(response)


# ---------------------------------------------------------------- framework / HTTP errors


def test_unknown_route_uses_envelope(client):
    error = assert_envelope(client.get("/does-not-exist"), 404, "not_found")
    assert error["message"] == "Not Found"


def test_method_not_allowed_uses_envelope_and_keeps_allow_header(client):
    response = client.post("/health")
    error = assert_envelope(response, 405, "method_not_allowed")
    assert error["message"] == "Method Not Allowed"
    assert "GET" in response.headers["allow"]


def test_http_exception_detail_is_not_exposed(client):
    response = client.get("/_t/http-exception")
    error = assert_envelope(response, 400, "bad_request")
    assert error["message"] == "Bad Request"
    assert_no_leaks(response)


def test_http_exception_500_is_generic(client):
    response = client.get("/_t/http-exception-500")
    error = assert_envelope(response, 500, "internal_error")
    assert error["message"] == "An unexpected error occurred."
    assert_no_leaks(response)


# ---------------------------------------------------------------- validation errors


def test_query_and_path_validation_error(client):
    response = client.get("/_t/int/not-a-number-marker")
    error = assert_envelope(response, 422, "validation_error")
    assert error["message"] == "Request validation failed."
    locations = {tuple(d["location"]) for d in error["details"]}
    assert ("path", "value") in locations
    assert ("query", "limit") in locations
    for detail in error["details"]:
        assert set(detail) == {"location", "message", "type"}
    assert "not-a-number-marker" not in response.text  # submitted input is never echoed


def test_body_validation_error_does_not_echo_input(client):
    response = client.post("/_t/items", json={"name": "ok", "count": SECRET})
    error = assert_envelope(response, 422, "validation_error")
    assert [d["location"] for d in error["details"]] == [["body", "count"]]
    assert SECRET not in response.text


def test_missing_field_validation_error(client):
    error = assert_envelope(client.post("/_t/items", json={}), 422, "validation_error")
    assert {tuple(d["location"]) for d in error["details"]} == {("body", "name"), ("body", "count")}


def test_malformed_json_is_a_validation_error_without_echo(client):
    response = client.post("/_t/items", content=f'{{"name": "{SECRET}", ', headers={"Content-Type": "application/json"})
    assert_envelope(response, 422, "validation_error")
    assert SECRET not in response.text


def test_valid_request_still_works(client):
    response = client.post("/_t/items", json={"name": "ok", "count": 2})
    assert response.status_code == 200
    assert response.json() == {"name": "ok", "count": 2}


# ---------------------------------------------------------------- unexpected exceptions


def test_unexpected_exception_returns_safe_500(client):
    response = client.get("/_t/boom")
    error = assert_envelope(response, 500, "internal_error")
    assert error["message"] == "An unexpected error occurred."
    assert set(error) == {"code", "message", "request_id"}
    assert_no_leaks(response)


def test_response_validation_failure_is_a_safe_500(client):
    response = client.get("/_t/bad-response")
    assert_envelope(response, 500, "internal_error")
    assert_no_leaks(response)
    assert SECRET not in response.text


def test_debug_setting_never_exposes_tracebacks():
    client = TestClient(build_app(Settings(app_debug=True)), raise_server_exceptions=False)
    response = client.get("/_t/boom")
    assert_envelope(response, 500, "internal_error")
    assert_no_leaks(response)
    assert "text/html" not in response.headers["content-type"]


# ---------------------------------------------------------------- request IDs


def test_request_id_generated_when_absent(client):
    response = client.get("/health")
    assert response.status_code == 200
    request_id = response.headers["X-Request-ID"]
    assert len(request_id) == 32 and request_id.isalnum()


def test_valid_incoming_request_id_is_echoed_everywhere(client):
    headers = {"X-Request-ID": "trace-abc.123_XYZ"}
    assert client.get("/health", headers=headers).headers["X-Request-ID"] == "trace-abc.123_XYZ"
    for path in ("/does-not-exist", "/_t/default/NotFoundError", "/_t/boom", "/_t/int/x"):
        response = client.get(path, headers=headers)
        assert response.headers["X-Request-ID"] == "trace-abc.123_XYZ"
        assert response.json()["error"]["request_id"] == "trace-abc.123_XYZ"


@pytest.mark.parametrize("bad", ["has space", "x" * 65, "semi;colon", "<script>", 'quote"'])
def test_malformed_request_id_is_replaced(client, bad):
    response = client.get("/health", headers={"X-Request-ID": bad})
    assert response.headers["X-Request-ID"] != bad
    assert len(response.headers["X-Request-ID"]) == 32


# ---------------------------------------------------------------- logging behavior


def captured_app() -> tuple[TestClient, io.StringIO]:
    app = build_app()
    stream = io.StringIO()
    configure_logging(Settings(), stream=stream)  # re-point output after create_app configured stderr
    return TestClient(app, raise_server_exceptions=False), stream


def log_records(stream: io.StringIO) -> list[dict]:
    return [json.loads(line) for line in stream.getvalue().splitlines() if line.strip()]


def test_unexpected_exception_is_logged_with_context_and_redaction():
    client, stream = captured_app()
    response = client.get("/_t/boom?token=abc-query-secret", headers={"X-Request-ID": "req-500"})
    assert response.status_code == 500
    (record,) = [r for r in log_records(stream) if r["message"] == "Unhandled exception"]
    assert record["level"] == "ERROR"
    assert record["logger"] == "app.core.error_handlers"
    assert record["fields"]["request_id"] == "req-500"
    assert record["fields"]["error_code"] == "internal_error"
    assert record["fields"]["status_code"] == 500
    assert record["fields"]["path"] == "/_t/boom"
    assert "RuntimeError" in record["exception"]  # diagnostics are kept in the log...
    assert SECRET not in stream.getvalue()  # ...but secrets are redacted
    assert "abc-query-secret" not in stream.getvalue()  # query string is not logged


def test_5xx_app_error_is_logged_as_error_4xx_as_info():
    client, stream = captured_app()
    client.get("/_t/default/ServiceUnavailableError")
    client.get("/_t/default/NotFoundError")
    by_code = {
        r["fields"]["error_code"]: r for r in log_records(stream) if r["message"].startswith("Application error")
    }
    assert by_code["service_unavailable"]["level"] == "ERROR"
    assert "exception" in by_code["service_unavailable"]
    assert by_code["not_found"]["level"] == "INFO"
    assert "exception" not in by_code["not_found"]


def test_5xx_custom_message_is_logged_but_secret_redacted():
    client, stream = captured_app()
    client.get("/_t/custom-5xx")
    output = stream.getvalue()
    assert "cannot reach db.internal" in output  # useful detail stays in logs
    assert SECRET not in output


def test_validation_error_is_logged_without_input_values():
    client, stream = captured_app()
    client.post("/_t/items", json={"name": "ok", "count": SECRET})
    (record,) = [r for r in log_records(stream) if r["message"] == "Request validation failed"]
    assert record["level"] == "INFO"
    assert record["fields"]["error_count"] == 1
    assert SECRET not in stream.getvalue()


def test_unhandled_exception_logs_via_standard_logging(caplog):
    client = TestClient(build_app(), raise_server_exceptions=False)
    with caplog.at_level(logging.INFO):
        client.get("/_t/boom")
    record = next(r for r in caplog.records if r.getMessage() == "Unhandled exception")
    assert record.levelno == logging.ERROR
    assert record.exc_info is not None


# ---------------------------------------------------------------- reuse and documentation


def test_openapi_documents_error_envelope(client):
    schema = client.get("/openapi.json").json()
    assert "ErrorResponse" in schema["components"]["schemas"]
    responses = schema["paths"]["/health"]["get"]["responses"]
    assert responses["500"]["content"]["application/json"]["schema"]["$ref"].endswith("/ErrorResponse")


def test_successful_responses_are_unchanged(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "CyberSentinel AI"}
