"""Unit test for app.core.error_handlers.error_response's defensive request_id handling.

Every real request carries a request_id (RequestIDMiddleware always sets one), so this exercises a
path that is otherwise unreachable through the HTTP-level tests in test_errors.py: a Request whose
state was never touched by the middleware.
"""

from starlette.requests import Request

from app.core.error_handlers import error_response


def bare_request() -> Request:
    # A minimal ASGI scope with no middleware involved, so request.state.request_id is never set.
    return Request(scope={"type": "http", "headers": []})


def test_error_response_without_a_request_id_omits_it_and_the_header():
    response = error_response(bare_request(), 500, "internal_error", "An unexpected error occurred.")
    assert "X-Request-ID" not in response.headers
    assert b'"request_id"' not in response.body


def test_error_response_with_a_request_id_includes_it_and_the_header():
    request = bare_request()
    request.state.request_id = "req-123"
    response = error_response(request, 404, "not_found", "Not Found")
    assert response.headers["X-Request-ID"] == "req-123"
    assert b'"request_id":"req-123"' in response.body
