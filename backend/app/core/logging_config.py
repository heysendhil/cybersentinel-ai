"""Application logging foundation (standard-library logging only).

- Level and format come from settings (LOG_LEVEL, LOG_FORMAT).
- Every record has: timestamp (UTC), level, logger, message; extra fields are kept structured.
- Sensitive values are redacted at output time by the formatters (records are not mutated).
- configure_logging() is idempotent: it never leaves more than one managed handler installed.

This is operational logging only. Security audit logging is a separate, later concern.
"""

import json
import logging
import re
import sys
from collections.abc import Mapping
from datetime import UTC, datetime
from typing import IO, Any

from app.core.config import Settings, get_settings

REDACTED = "[REDACTED]"
MANAGED_HANDLER_ATTR = "_cybersentinel_managed"

# Loggers that uvicorn configures itself; routed through our handler so they share format and redaction.
_SERVER_LOGGERS = ("uvicorn", "uvicorn.error", "uvicorn.access")

_KEY_WORDS = "password|passwd|pwd|passphrase|secret|token|api[_-]?key|authorization|cookie|credential|private[_-]?key|session[_-]?id"
_SENSITIVE_KEY = re.compile(_KEY_WORDS, re.IGNORECASE)

_HEADER_LINE = re.compile(r"((?:authorization|cookie|set-cookie)[\"']?\s*[:=]\s*)[^\n]+", re.IGNORECASE)
_BEARER = re.compile(r"\b(bearer|basic)\s+[A-Za-z0-9._~+/=-]+", re.IGNORECASE)
_KEY_VALUE = re.compile(
    "([\"']?[\\w.-]*(?:" + _KEY_WORDS + ")[\\w.-]*[\"']?\\s*[:=]\\s*)(?:\"[^\"]*\"|'[^']*'|[^\\s,;&}\"']+)",
    re.IGNORECASE,
)
_URL_CREDENTIALS = re.compile(r"(://[^\s:/@]+:)[^\s@/]+(?=@)")
_JWT = re.compile(r"\beyJ[\w-]{5,}\.[\w-]{5,}\.[\w-]*")
_PROVIDER_KEY = re.compile(r"\bsk-[A-Za-z0-9_-]{10,}")

# Attributes every LogRecord has; anything else was passed via `extra=` and is a structured field.
_STANDARD_ATTRS = frozenset(logging.LogRecord("", 0, "", 0, "", (), None).__dict__) | {
    "message",
    "asctime",
    "taskName",
    "color_message",  # uvicorn's ANSI-colored duplicate of the message; noise in structured output
}


def redact_text(text: str) -> str:
    """Mask credentials, bearer/basic tokens, JWTs, key=value secrets and URL passwords in free text."""
    text = _HEADER_LINE.sub(lambda m: m.group(1) + REDACTED, text)
    text = _BEARER.sub(lambda m: f"{m.group(1)} {REDACTED}", text)
    text = _KEY_VALUE.sub(lambda m: m.group(1) + REDACTED, text)
    text = _URL_CREDENTIALS.sub(lambda m: m.group(1) + REDACTED, text)
    text = _JWT.sub(REDACTED, text)
    return _PROVIDER_KEY.sub(REDACTED, text)


def redact_value(value: Any, key: object = None) -> Any:
    """Redact a structured field: by key name first, then by content. Result is JSON-friendly."""
    if key is not None and _SENSITIVE_KEY.search(str(key)):
        return REDACTED
    if isinstance(value, str):
        return redact_text(value)
    if isinstance(value, Mapping):
        return {str(k): redact_value(v, k) for k, v in value.items()}
    if isinstance(value, (list, tuple, set, frozenset)):
        return [redact_value(v) for v in value]
    if value is None or isinstance(value, (bool, int, float)):
        return value
    return redact_text(str(value))


def _iso_utc(created: float) -> str:
    stamp = datetime.fromtimestamp(created, tz=UTC)
    return stamp.isoformat(timespec="milliseconds").replace("+00:00", "Z")


class _SafeFormatter(logging.Formatter):
    def _parts(self, record: logging.LogRecord) -> tuple[str, dict[str, Any], str | None]:
        message = redact_text(record.getMessage())
        fields = {k: redact_value(v, k) for k, v in record.__dict__.items() if k not in _STANDARD_ATTRS}
        exception = None
        if record.exc_info and record.exc_info[0] is not None:
            exception = redact_text(self.formatException(record.exc_info))
        elif record.exc_text:
            exception = redact_text(record.exc_text)
        return message, fields, exception


class JsonFormatter(_SafeFormatter):
    """One JSON object per line: timestamp, level, logger, message, optional fields/exception."""

    def format(self, record: logging.LogRecord) -> str:
        message, fields, exception = self._parts(record)
        payload: dict[str, Any] = {
            "timestamp": _iso_utc(record.created),
            "level": record.levelname,
            "logger": record.name,
            "message": message,
        }
        if fields:
            payload["fields"] = fields
        if exception:
            payload["exception"] = exception
        return json.dumps(payload, default=str, ensure_ascii=False)


class TextFormatter(_SafeFormatter):
    """Human-readable single line for local development."""

    def format(self, record: logging.LogRecord) -> str:
        message, fields, exception = self._parts(record)
        line = f"{_iso_utc(record.created)} {record.levelname:<8} {record.name} {message}"
        if fields:
            line += " " + " ".join(f"{k}={json.dumps(v, default=str, ensure_ascii=False)}" for k, v in fields.items())
        if exception:
            line += "\n" + exception
        return line


class _StderrHandler(logging.StreamHandler):
    """Writes to the *current* sys.stderr, so it stays valid when test runners swap the stream."""

    def __init__(self) -> None:
        super().__init__()

    @property
    def stream(self) -> IO[str]:  # type: ignore[override]
        return sys.stderr

    @stream.setter
    def stream(self, value: IO[str]) -> None:
        pass


def _remove_managed_handlers(logger: logging.Logger) -> None:
    for handler in list(logger.handlers):
        if getattr(handler, MANAGED_HANDLER_ATTR, False):
            logger.removeHandler(handler)
            handler.close()


def configure_logging(settings: Settings | None = None, stream: IO[str] | None = None) -> None:
    """Install exactly one managed root handler using the level and format from settings.

    Safe to call repeatedly. Handlers not created here (e.g. pytest's caplog) are left untouched.
    """
    settings = settings or get_settings()
    root = logging.getLogger()
    _remove_managed_handlers(root)

    handler: logging.Handler = logging.StreamHandler(stream) if stream is not None else _StderrHandler()
    setattr(handler, MANAGED_HANDLER_ATTR, True)
    handler.setFormatter(JsonFormatter() if settings.log_format == "json" else TextFormatter())
    root.addHandler(handler)
    root.setLevel(settings.log_level)

    for name in _SERVER_LOGGERS:
        server_logger = logging.getLogger(name)
        server_logger.handlers.clear()
        server_logger.propagate = True


def is_logging_configured() -> bool:
    """True when the managed root handler is installed."""
    return any(getattr(h, MANAGED_HANDLER_ATTR, False) for h in logging.getLogger().handlers)


def reset_logging() -> None:
    """Remove the managed handler and restore the default root level. Intended for tests and shutdown."""
    root = logging.getLogger()
    _remove_managed_handlers(root)
    root.setLevel(logging.WARNING)
