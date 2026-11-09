"""Application exception types.

Contract: the `message` of an AppError with a status below 500 is written for API clients and must
never contain secrets, credentials, internal paths or raw exception text. For 5xx errors the client
always receives the class's generic `default_message`; any custom message is only logged.
Put the underlying cause in `raise ... from cause` so it is logged, not returned.
"""

from http import HTTPStatus

# Stable, generic error codes by HTTP status. Business-specific codes are added in later phases.
HTTP_ERROR_CODES: dict[int, str] = {
    400: "bad_request",
    401: "unauthenticated",
    403: "forbidden",
    404: "not_found",
    405: "method_not_allowed",
    409: "conflict",
    413: "payload_too_large",
    415: "unsupported_media_type",
    422: "validation_error",
    429: "too_many_requests",
    500: "internal_error",
    503: "service_unavailable",
}


def code_for_status(status_code: int) -> str:
    return HTTP_ERROR_CODES.get(status_code, "internal_error" if status_code >= 500 else "http_error")


def phrase_for_status(status_code: int) -> str:
    try:
        return HTTPStatus(status_code).phrase
    except ValueError:
        return "Error"


class AppError(Exception):
    status_code: int = 500
    code: str = "internal_error"
    default_message: str = "An unexpected error occurred."

    def __init__(self, message: str | None = None) -> None:
        self.message = message or self.default_message
        super().__init__(self.message)

    @property
    def client_message(self) -> str:
        """Message that is safe to return to API clients."""
        return self.message if self.status_code < 500 else self.default_message


class BadRequestError(AppError):
    status_code = 400
    code = "bad_request"
    default_message = "The request could not be processed."


class UnauthorizedError(AppError):
    status_code = 401
    code = "unauthenticated"
    default_message = "Authentication is required."


class ForbiddenError(AppError):
    status_code = 403
    code = "forbidden"
    default_message = "You do not have permission to perform this action."


class NotFoundError(AppError):
    status_code = 404
    code = "not_found"
    default_message = "The requested resource was not found."


class ConflictError(AppError):
    status_code = 409
    code = "conflict"
    default_message = "The request conflicts with the current state of the resource."


class InternalError(AppError):
    status_code = 500
    code = "internal_error"
    default_message = "An unexpected error occurred."


class ServiceUnavailableError(AppError):
    status_code = 503
    code = "service_unavailable"
    default_message = "The service is temporarily unavailable."
