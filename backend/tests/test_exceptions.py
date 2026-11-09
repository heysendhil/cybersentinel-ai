"""Unit tests for the exception/error-code helpers in app/core/exceptions.py.

These are pure functions with no FastAPI involved, kept as a dedicated fast unit-test file
(the testing-pyramid base) separate from the HTTP-level tests in test_errors.py.
"""

import pytest

from app.core.exceptions import (
    AppError,
    BadRequestError,
    ConflictError,
    ForbiddenError,
    InternalError,
    NotFoundError,
    ServiceUnavailableError,
    UnauthorizedError,
    code_for_status,
    phrase_for_status,
)

KNOWN_APP_ERRORS = [
    (BadRequestError, 400, "bad_request"),
    (UnauthorizedError, 401, "unauthenticated"),
    (ForbiddenError, 403, "forbidden"),
    (NotFoundError, 404, "not_found"),
    (ConflictError, 409, "conflict"),
    (InternalError, 500, "internal_error"),
    (ServiceUnavailableError, 503, "service_unavailable"),
]


@pytest.mark.parametrize(("error_class", "status", "code"), KNOWN_APP_ERRORS)
def test_each_app_error_pairs_its_declared_status_and_code(error_class, status, code):
    assert error_class.status_code == status
    assert error_class.code == code
    assert issubclass(error_class, AppError)


@pytest.mark.parametrize(("status", "code"), [(s, c) for _, s, c in KNOWN_APP_ERRORS])
def test_code_for_status_matches_known_codes(status, code):
    assert code_for_status(status) == code


def test_code_for_status_unknown_4xx_has_a_generic_fallback():
    assert code_for_status(418) == "http_error"


def test_code_for_status_unknown_5xx_falls_back_to_internal_error():
    assert code_for_status(599) == "internal_error"


def test_phrase_for_status_known_code():
    assert phrase_for_status(404) == "Not Found"


def test_phrase_for_status_unknown_code_does_not_raise():
    # HTTPStatus(999) raises ValueError; the helper must degrade to a safe generic phrase.
    assert phrase_for_status(999) == "Error"


def test_app_error_default_message_and_status():
    error = AppError()
    assert error.status_code == 500
    assert error.message == AppError.default_message
    assert str(error) == AppError.default_message


def test_app_error_custom_message_is_kept_on_the_instance():
    error = NotFoundError("Widget 42 was not found")
    assert error.message == "Widget 42 was not found"


@pytest.mark.parametrize("error_class", [BadRequestError, NotFoundError, ConflictError])
def test_client_message_returns_custom_text_below_500(error_class):
    error = error_class("a safe, specific message")
    assert error.client_message == "a safe, specific message"


@pytest.mark.parametrize("error_class", [InternalError, ServiceUnavailableError])
def test_client_message_hides_custom_text_at_500_and_above(error_class):
    error = error_class("message with internal detail that must not reach clients")
    assert error.client_message == error_class.default_message
    assert error.client_message != error.message
