"""Tests for P1-T05: logging foundation."""

import io
import json
import logging
from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.factory import create_app
from app.core.logging_config import (
    MANAGED_HANDLER_ATTR,
    REDACTED,
    configure_logging,
    redact_text,
    redact_value,
    reset_logging,
)

# Values used only inside tests to prove they never reach log output.
SECRET_VALUES = [
    "hunter2-test-value",
    "abc123-token-test-value",
    "sk-testkeytestkeytestkey",
    "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJ0ZXN0In0.c2lnbmF0dXJl",
    "urlpass-test-value",
]


def managed_handlers() -> list[logging.Handler]:
    return [h for h in logging.getLogger().handlers if getattr(h, MANAGED_HANDLER_ATTR, False)]


def configured(level: str = "INFO", fmt: str = "json") -> io.StringIO:
    stream = io.StringIO()
    configure_logging(Settings(log_level=level, log_format=fmt), stream=stream)
    return stream


def json_lines(stream: io.StringIO) -> list[dict]:
    return [json.loads(line) for line in stream.getvalue().splitlines() if line.strip()]


# ---------------------------------------------------------------- initialization


def test_logger_initialization_installs_one_managed_handler():
    configured()
    assert len(managed_handlers()) == 1
    assert logging.getLogger().level == logging.INFO


def test_reset_logging_removes_handler_and_restores_level():
    configured("DEBUG")
    reset_logging()
    assert managed_handlers() == []
    assert logging.getLogger().level == logging.WARNING


def test_default_stream_is_current_stderr(capsys):
    configure_logging(Settings())
    logging.getLogger("app.test").info("hello stderr")
    assert "hello stderr" in capsys.readouterr().err


def test_server_loggers_routed_through_managed_handler():
    configured()
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        server_logger = logging.getLogger(name)
        assert server_logger.handlers == []
        assert server_logger.propagate is True


# ---------------------------------------------------------------- configured level


@pytest.mark.parametrize(
    ("level", "expected"),
    [
        ("DEBUG", ["DEBUG", "INFO", "WARNING", "ERROR"]),
        ("INFO", ["INFO", "WARNING", "ERROR"]),
        ("WARNING", ["WARNING", "ERROR"]),
        ("ERROR", ["ERROR"]),
    ],
)
def test_configured_log_level_is_respected(level, expected):
    stream = configured(level)
    log = logging.getLogger("app.levels")
    log.debug("d")
    log.info("i")
    log.warning("w")
    log.error("e")
    assert [line["level"] for line in json_lines(stream)] == expected


def test_log_level_comes_from_environment(monkeypatch):
    monkeypatch.setenv("LOG_LEVEL", "error")
    stream = io.StringIO()
    configure_logging(Settings(), stream=stream)
    logging.getLogger("app.env").warning("hidden")
    logging.getLogger("app.env").error("shown")
    assert [line["message"] for line in json_lines(stream)] == ["shown"]


# ---------------------------------------------------------------- structured output


def test_json_record_has_required_fields():
    stream = configured()
    logging.getLogger("app.structured").info("something happened")
    (record,) = json_lines(stream)
    assert set(record) == {"timestamp", "level", "logger", "message"}
    assert record["level"] == "INFO"
    assert record["logger"] == "app.structured"
    assert record["message"] == "something happened"
    parsed = datetime.fromisoformat(record["timestamp"])  # Python 3.11+ parses a trailing "Z" directly
    assert parsed.utcoffset().total_seconds() == 0


def test_json_extra_fields_are_structured():
    stream = configured()
    logging.getLogger("app.structured").info("scan done", extra={"host_count": 3, "region": "eu"})
    (record,) = json_lines(stream)
    assert record["fields"] == {"host_count": 3, "region": "eu"}


def test_uvicorn_color_message_is_not_a_structured_field():
    stream = configured()
    logging.getLogger("uvicorn.error").info("Started", extra={"color_message": "\x1b[36mStarted\x1b[0m"})
    (record,) = json_lines(stream)
    assert "fields" not in record


def test_json_exception_is_included():
    stream = configured()
    try:
        raise ValueError("boom")
    except ValueError:
        logging.getLogger("app.structured").exception("failed")
    (record,) = json_lines(stream)
    assert record["message"] == "failed"
    assert "ValueError: boom" in record["exception"]


def test_text_format_is_human_readable():
    stream = configured("INFO", "text")
    logging.getLogger("app.dev").info("hello dev", extra={"count": 2})
    output = stream.getvalue().strip()
    assert not output.startswith("{")
    assert "INFO" in output and "app.dev" in output and "hello dev" in output
    assert "count=2" in output


def test_text_format_includes_exception_on_its_own_line():
    stream = configured("INFO", "text")
    try:
        raise ValueError("boom")
    except ValueError:
        logging.getLogger("app.dev").exception("failed")
    output = stream.getvalue()
    assert "failed\nTraceback" in output
    assert "ValueError: boom" in output


def test_cached_exc_text_is_used_when_exc_info_is_absent():
    # logging.Formatter caches a record's formatted traceback in exc_text after the first format()
    # call. A record can reach our formatter with exc_text already set but exc_info cleared;
    # the traceback must still be included (and still redacted).
    stream = configured()
    record = logging.LogRecord("app.cache", logging.ERROR, __file__, 1, "failed", (), None)
    record.exc_info = None
    record.exc_text = "Traceback (most recent call last):\npassword=hunter2-test-value\nValueError: boom"
    logging.getLogger().handlers[-1].handle(record)
    (entry,) = json_lines(stream)
    assert "ValueError: boom" in entry["exception"]
    assert "hunter2-test-value" not in stream.getvalue()


def test_redact_value_fallback_covers_unknown_types():
    class Indicator:
        def __str__(self) -> str:
            return "ip=203.0.113.5 password=hunter2-test-value"

    stream = configured()
    logging.getLogger("app.fallback").info("enrichment done", extra={"indicator": Indicator()})
    (record,) = json_lines(stream)
    assert record["fields"]["indicator"] == "ip=203.0.113.5 password=[REDACTED]"


# ---------------------------------------------------------------- duplicate handlers


def test_repeated_configuration_does_not_duplicate_handlers():
    for _ in range(3):
        stream = configured()
    assert len(managed_handlers()) == 1
    logging.getLogger("app.dup").info("once")
    assert len(json_lines(stream)) == 1


def test_repeated_app_creation_does_not_duplicate_handlers():
    create_app(Settings())
    create_app(Settings())
    create_app(Settings())
    assert len(managed_handlers()) == 1


def test_foreign_handlers_are_preserved():
    foreign = logging.NullHandler()
    logging.getLogger().addHandler(foreign)
    try:
        configured()
        configured()
        assert foreign in logging.getLogger().handlers
        assert len(managed_handlers()) == 1
    finally:
        logging.getLogger().removeHandler(foreign)


# ---------------------------------------------------------------- sensitive data protection


@pytest.mark.parametrize("fmt", ["json", "text"])
def test_secrets_in_messages_are_redacted(fmt):
    stream = configured("INFO", fmt)
    log = logging.getLogger("app.secrets")
    log.info("login failed password=hunter2-test-value for user")
    log.info("header Authorization: Bearer abc123-token-test-value")
    log.info('payload {"api_key": "sk-testkeytestkeytestkey", "note": "ok"}')
    log.info("token %s", "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJ0ZXN0In0.c2lnbmF0dXJl")
    log.info("connecting postgresql://svc:urlpass-test-value@db.internal:5432/app")
    log.info("GET /path?token=abc123-token-test-value&page=2")
    output = stream.getvalue()
    for secret in SECRET_VALUES:
        assert secret not in output
    assert REDACTED in output
    assert "page=2" in output  # non-sensitive parts survive
    assert "db.internal" in output


@pytest.mark.parametrize("fmt", ["json", "text"])
def test_secrets_in_structured_fields_are_redacted(fmt):
    stream = configured("INFO", fmt)
    logging.getLogger("app.secrets").info(
        "user event",
        extra={
            "password": "hunter2-test-value",
            "api_key": "sk-testkeytestkeytestkey",
            "headers": {"Authorization": "Bearer abc123-token-test-value", "accept": "json"},
            "nested": [{"client_secret": "hunter2-test-value"}],
            "safe": "visible",
        },
    )
    output = stream.getvalue()
    assert "hunter2-test-value" not in output
    assert "sk-testkeytestkeytestkey" not in output
    assert "abc123-token-test-value" not in output
    assert "visible" in output


def test_secrets_in_exceptions_are_redacted():
    stream = configured()
    try:
        raise RuntimeError("connect failed password=hunter2-test-value")
    except RuntimeError:
        logging.getLogger("app.secrets").exception("db error")
    assert "hunter2-test-value" not in stream.getvalue()


def test_redaction_does_not_mutate_the_log_record():
    record = logging.LogRecord("x", logging.INFO, __file__, 1, "password=hunter2-test-value", (), None)
    configured()
    logging.getLogger().handlers[-1].format(record)
    assert record.msg == "password=hunter2-test-value"


def test_redact_helpers_keep_normal_values():
    assert redact_text("scan of 10.0.0.5 finished in 3s") == "scan of 10.0.0.5 finished in 3s"
    assert redact_value({"count": 3, "ok": True, "none": None}) == {"count": 3, "ok": True, "none": None}
    assert redact_value("x", key="DB_PASSWORD") == REDACTED


def test_uvicorn_access_log_query_tokens_are_redacted():
    stream = configured()
    logging.getLogger("uvicorn.access").info(
        '%s - "%s %s HTTP/%s" %d', "127.0.0.1:5000", "GET", "/x?token=abc123-token-test-value", "1.1", 200
    )
    output = stream.getvalue()
    assert "abc123-token-test-value" not in output
    assert "GET" in output


def test_settings_secret_is_never_logged():
    stream = configured()
    settings = Settings(db_password="hunter2-test-value")
    logging.getLogger("app.secrets").info("settings loaded: %r", settings)
    logging.getLogger("app.secrets").info("settings dump", extra={"settings": settings.model_dump()})
    assert "hunter2-test-value" not in stream.getvalue()


# ---------------------------------------------------------------- request payloads and startup logging


def test_request_payloads_and_headers_are_not_logged():
    stream = configured("DEBUG")
    client = TestClient(create_app(Settings(log_level="DEBUG")))
    # create_app reconfigures logging to stderr; re-point the capture stream afterwards
    configure_logging(Settings(log_level="DEBUG"), stream=stream)
    client.post(
        "/health?token=abc123-token-test-value",
        json={"password": "hunter2-test-value", "note": "payload-marker-text"},
        headers={"Authorization": "Bearer abc123-token-test-value"},
    )
    client.get("/api/v1/unknown", headers={"Cookie": "session=hunter2-test-value"})
    output = stream.getvalue()
    for leaked in ("hunter2-test-value", "abc123-token-test-value", "payload-marker-text"):
        assert leaked not in output


def test_startup_and_shutdown_are_logged_without_secrets(caplog):
    settings = Settings(app_env="test", log_level="INFO", db_password="hunter2-test-value")
    with caplog.at_level(logging.INFO), TestClient(create_app(settings)):
        pass
    messages = [r.getMessage() for r in caplog.records]
    assert "Starting CyberSentinel AI" in messages
    assert "Stopping CyberSentinel AI" in messages
    started = next(r for r in caplog.records if r.getMessage().startswith("Starting"))
    assert started.environment == "test"
    assert started.version == "0.0.0"
    assert started.cors_origin_count == 0
    assert "hunter2-test-value" not in repr([r.__dict__ for r in caplog.records])
