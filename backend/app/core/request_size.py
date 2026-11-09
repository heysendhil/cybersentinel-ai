"""Request body size limit (SEC-09).

Rejects bodies larger than Settings.max_request_body_bytes with 413 and the standard error envelope.
Two checks, because a declared length can be absent (chunked transfer encoding) or wrong:

1. A declared Content-Length over the limit is rejected before any of the body is read.
2. Otherwise the body is counted as it streams in; the first chunk that takes the total over the limit
   raises a 413 HTTPException to whatever is reading the body, which the registered exception handlers
   turn into the standard envelope. Nothing beyond the limit is passed on to the application.

A route that never reads its body is never rejected by the streaming check — there is nothing to protect.
Body content is never logged.
"""

import logging

from starlette.datastructures import Headers
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.requests import Request
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.error_handlers import error_response
from app.core.exceptions import code_for_status, phrase_for_status

logger = logging.getLogger(__name__)

PAYLOAD_TOO_LARGE = 413


def _declared_length(headers: Headers) -> int | None:
    """The Content-Length header as an int, or None when absent or malformed (the streaming check still
    applies either way, so a malformed header can't be used to slip past the limit)."""
    value = headers.get("content-length")
    if value is None or not value.isdigit():
        return None
    return int(value)


class RequestSizeLimitMiddleware:
    def __init__(self, app: ASGIApp, max_body_bytes: int) -> None:
        self.app = app
        self.max_body_bytes = max_body_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        declared = _declared_length(Headers(scope=scope))
        if declared is not None and declared > self.max_body_bytes:
            request = Request(scope)
            self._log_rejection(request, declared)
            response = error_response(
                request, PAYLOAD_TOO_LARGE, code_for_status(PAYLOAD_TOO_LARGE), phrase_for_status(PAYLOAD_TOO_LARGE)
            )
            await response(scope, receive, send)
            return

        received = 0

        async def limited_receive() -> Message:
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_body_bytes:
                    self._log_rejection(Request(scope), received)
                    raise StarletteHTTPException(status_code=PAYLOAD_TOO_LARGE)
            return message

        await self.app(scope, limited_receive, send)

    def _log_rejection(self, request: Request, size: int) -> None:
        logger.info(
            "Request body exceeds size limit",
            extra={
                "request_id": getattr(request.state, "request_id", None),
                "method": request.method,
                "path": request.url.path,
                "body_bytes_at_rejection": size,
                "max_body_bytes": self.max_body_bytes,
            },
        )
