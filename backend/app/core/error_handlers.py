"""Global exception handlers producing the standard, safe error envelope."""

import logging
from collections.abc import Mapping

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.exceptions import AppError, code_for_status, phrase_for_status
from app.core.request_id import REQUEST_ID_HEADER, get_request_id
from app.schemas.error import ErrorBody, ErrorDetail, ErrorResponse

logger = logging.getLogger(__name__)

INTERNAL_ERROR_MESSAGE = "An unexpected error occurred."
VALIDATION_ERROR_MESSAGE = "Request validation failed."


def error_response(
    request: Request,
    status_code: int,
    code: str,
    message: str,
    details: list[ErrorDetail] | None = None,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    request_id = get_request_id(request)
    body = ErrorResponse(error=ErrorBody(code=code, message=message, request_id=request_id, details=details))
    response_headers = dict(headers or {})
    if request_id:
        response_headers[REQUEST_ID_HEADER] = request_id
    return JSONResponse(body.model_dump(exclude_none=True), status_code=status_code, headers=response_headers)


def _log_context(request: Request, status_code: int, code: str) -> dict[str, object]:
    # Path only: the query string can carry tokens and is deliberately left out.
    return {
        "request_id": get_request_id(request),
        "error_code": code,
        "status_code": status_code,
        "method": request.method,
        "path": request.url.path,
    }


async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    context = _log_context(request, exc.status_code, exc.code)
    if exc.status_code >= 500:
        logger.error("Application error: %s", exc.message, exc_info=exc, extra=context)
    else:
        logger.info("Application error: %s", exc.message, extra=context)
    return error_response(request, exc.status_code, exc.code, exc.client_message)


async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    # Routing errors (404/405) and raised HTTPExceptions. The free-text `detail` is never returned.
    code = code_for_status(exc.status_code)
    context = _log_context(request, exc.status_code, code)
    if exc.status_code >= 500:
        logger.error("HTTP error", exc_info=exc, extra=context)
        message = INTERNAL_ERROR_MESSAGE
    else:
        logger.debug("HTTP error", extra=context)
        message = phrase_for_status(exc.status_code)
    return error_response(request, exc.status_code, code, message, headers=exc.headers)


async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    # Only location, message and type are returned: never the submitted input or error context.
    details = [
        ErrorDetail(
            location=[str(part)[:100] for part in error.get("loc", ())],
            message=str(error.get("msg", "Invalid value")),
            type=str(error.get("type", "value_error")),
        )
        for error in exc.errors()
    ]
    context = _log_context(request, 422, code_for_status(422))
    logger.info("Request validation failed", extra={**context, "error_count": len(details)})
    return error_response(request, 422, code_for_status(422), VALIDATION_ERROR_MESSAGE, details=details)


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    context = _log_context(request, 500, code_for_status(500))
    logger.error("Unhandled exception", exc_info=exc, extra=context)
    return error_response(request, 500, code_for_status(500), INTERNAL_ERROR_MESSAGE)


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, app_error_handler)  # type: ignore[arg-type]
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)  # type: ignore[arg-type]
    app.add_exception_handler(RequestValidationError, validation_exception_handler)  # type: ignore[arg-type]
    app.add_exception_handler(Exception, unhandled_exception_handler)
