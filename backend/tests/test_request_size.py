"""Tests for the request body size limit (plan.md P1-T03, SEC-09; test.md T-VAL-07 "oversized bodies")."""

import logging

import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from pydantic import BaseModel, ValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import Settings
from app.core.factory import create_app
from app.core.request_size import RequestSizeLimitMiddleware

LIMIT = 100
BODY_MARKER = "body-content-must-never-be-logged"


class Payload(BaseModel):
    text: str


def make_app(limit: int = LIMIT) -> FastAPI:
    app = create_app(Settings(max_request_body_bytes=limit))

    @app.post("/echo-model")
    def echo_model(payload: Payload) -> dict[str, int]:
        return {"length": len(payload.text)}

    @app.post("/echo-raw")
    async def echo_raw(request: Request) -> dict[str, int]:
        return {"length": len(await request.body())}

    @app.post("/ignores-body")
    def ignores_body() -> dict[str, bool]:
        return {"ok": True}

    return app


@pytest.fixture
def client() -> TestClient:
    return TestClient(make_app())


def assert_413_envelope(response) -> None:
    assert response.status_code == 413
    error = response.json()["error"]
    assert error["code"] == "payload_too_large"
    assert error["request_id"] == response.headers["X-Request-ID"]
    assert BODY_MARKER not in response.text


# ---------------------------------------------------------------- through the real application


def test_body_below_the_limit_is_accepted(client):
    response = client.post("/echo-raw", content=b"x" * (LIMIT - 1))
    assert response.status_code == 200
    assert response.json() == {"length": LIMIT - 1}


def test_body_exactly_at_the_limit_is_accepted(client):
    response = client.post("/echo-raw", content=b"x" * LIMIT)
    assert response.status_code == 200
    assert response.json() == {"length": LIMIT}


def test_body_one_byte_over_the_limit_is_rejected(client):
    response = client.post("/echo-raw", content=b"x" * (LIMIT + 1))
    assert_413_envelope(response)


def test_oversized_json_body_is_rejected_before_validation(client):
    response = client.post("/echo-model", json={"text": BODY_MARKER * 10})
    assert_413_envelope(response)


def test_json_body_within_the_limit_still_validates_normally(client):
    assert client.post("/echo-model", json={"text": "hello"}).json() == {"length": 5}
    assert client.post("/echo-model", json={"wrong": "field"}).status_code == 422


def test_declared_oversize_is_rejected_even_when_the_route_ignores_the_body(client):
    response = client.post("/ignores-body", content=b"x" * (LIMIT + 1))
    assert_413_envelope(response)


def test_requests_without_a_body_are_unaffected(client):
    assert client.get("/health").status_code == 200
    assert client.post("/ignores-body").status_code == 200


def test_chunked_body_without_content_length_over_the_limit_is_rejected(client):
    def chunks():
        for _ in range(5):
            yield b"x" * 30  # 150 bytes total, no Content-Length header

    response = client.post("/echo-raw", content=chunks())
    assert_413_envelope(response)


def test_chunked_body_without_content_length_under_the_limit_is_accepted(client):
    def chunks():
        yield b"x" * 30
        yield b"x" * 30

    response = client.post("/echo-raw", content=chunks())
    assert response.status_code == 200
    assert response.json() == {"length": 60}


def test_default_limit_accepts_ordinary_requests():
    client = TestClient(make_app(limit=Settings().max_request_body_bytes))
    response = client.post("/echo-model", json={"text": "x" * 50_000})
    assert response.status_code == 200


def test_413_carries_cors_headers_when_cors_is_enabled():
    app = create_app(Settings(max_request_body_bytes=LIMIT, allowed_origins="http://localhost:3000"))
    response = TestClient(app).post(
        "/api/v1/anything", content=b"x" * (LIMIT + 1), headers={"Origin": "http://localhost:3000"}
    )
    assert response.status_code == 413
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"


def test_openapi_documents_413(client):
    schema = client.get("/openapi.json").json()
    assert "413" in schema["paths"]["/echo-raw"]["post"]["responses"]


# ---------------------------------------------------------------- middleware driven directly (ASGI)


def http_scope(headers: list[tuple[bytes, bytes]] | None = None) -> dict:
    return {
        "type": "http",
        "method": "POST",
        "path": "/x",
        "raw_path": b"/x",
        "query_string": b"",
        "headers": headers or [],
        "state": {},
    }


def receive_from(chunks: list[bytes]):
    messages = [
        {"type": "http.request", "body": chunk, "more_body": i < len(chunks) - 1} for i, chunk in enumerate(chunks)
    ]

    async def receive():
        return messages.pop(0)

    return receive


async def drain(scope, receive) -> None:
    """Run the middleware around an app that reads the whole body, as a route reading it would."""

    async def reader(scope, receive, send):
        while True:
            message = await receive()
            if not message.get("more_body"):
                break

    await RequestSizeLimitMiddleware(reader, max_body_bytes=LIMIT)(scope, receive, None)


@pytest.mark.anyio
async def test_multi_chunk_body_is_cut_off_at_the_chunk_that_crosses_the_limit():
    receive = receive_from([b"a" * 60, b"b" * 60, b"c" * 60])
    with pytest.raises(StarletteHTTPException) as exc_info:
        await drain(http_scope(), receive)
    assert exc_info.value.status_code == 413


@pytest.mark.anyio
async def test_chunk_crossing_the_limit_is_never_delivered_to_the_application():
    delivered: list[bytes] = []

    async def reader(scope, receive, send):
        while True:
            message = await receive()
            delivered.append(message["body"])
            if not message.get("more_body"):
                return

    middleware = RequestSizeLimitMiddleware(reader, max_body_bytes=LIMIT)
    with pytest.raises(StarletteHTTPException):
        await middleware(http_scope(), receive_from([b"a" * 60, b"b" * 60]), None)
    assert delivered == [b"a" * 60]


@pytest.mark.anyio
async def test_malformed_content_length_still_gets_the_streaming_check():
    scope = http_scope(headers=[(b"content-length", b"not-a-number")])
    with pytest.raises(StarletteHTTPException):
        await drain(scope, receive_from([b"x" * (LIMIT + 1)]))


@pytest.mark.anyio
async def test_understated_content_length_still_gets_the_streaming_check():
    scope = http_scope(headers=[(b"content-length", b"10")])
    with pytest.raises(StarletteHTTPException):
        await drain(scope, receive_from([b"x" * (LIMIT + 1)]))


@pytest.mark.anyio
async def test_declared_oversize_is_rejected_without_reading_the_body():
    async def receive():
        raise AssertionError("the body must not be read when Content-Length already exceeds the limit")

    sent: list[dict] = []

    async def send(message):
        sent.append(message)

    async def app(scope, receive, send):
        raise AssertionError("the application must not be called")

    scope = http_scope(headers=[(b"content-length", str(LIMIT + 1).encode())])
    await RequestSizeLimitMiddleware(app, max_body_bytes=LIMIT)(scope, receive, send)
    assert sent[0]["type"] == "http.response.start"
    assert sent[0]["status"] == 413


@pytest.mark.anyio
async def test_client_disconnect_message_is_passed_through_unchanged():
    received: list[dict] = []

    async def receive():
        return {"type": "http.disconnect"}

    async def app(scope, receive, send):
        received.append(await receive())

    await RequestSizeLimitMiddleware(app, max_body_bytes=LIMIT)(http_scope(), receive, None)
    assert received == [{"type": "http.disconnect"}]


@pytest.mark.anyio
async def test_non_http_scopes_pass_through_untouched():
    called: list[str] = []

    async def app(scope, receive, send):
        called.append(scope["type"])

    await RequestSizeLimitMiddleware(app, max_body_bytes=LIMIT)({"type": "lifespan"}, None, None)
    assert called == ["lifespan"]


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


# ---------------------------------------------------------------- configuration


def test_default_limit_is_one_mebibyte():
    assert Settings().max_request_body_bytes == 1_048_576


def test_limit_is_configurable_from_the_environment(monkeypatch):
    monkeypatch.setenv("MAX_REQUEST_BODY_BYTES", "2048")
    assert Settings().max_request_body_bytes == 2048


@pytest.mark.parametrize("bad", ["0", "-1", "lots"])
def test_invalid_limit_is_rejected(monkeypatch, bad):
    monkeypatch.setenv("MAX_REQUEST_BODY_BYTES", bad)
    with pytest.raises(ValidationError):
        Settings()


# ---------------------------------------------------------------- logging


@pytest.mark.parametrize("chunked", [False, True])
def test_rejection_is_logged_without_body_content(client, chunked):
    records: list[logging.LogRecord] = []

    class Capture(logging.Handler):
        def emit(self, record):
            records.append(record)

    logger = logging.getLogger("app.core.request_size")
    handler = Capture()
    logger.addHandler(handler)
    try:
        body = (BODY_MARKER * 10).encode()
        content = iter([body]) if chunked else body
        client.post("/echo-raw", content=content)
    finally:
        logger.removeHandler(handler)

    assert len(records) == 1
    record = records[0]
    assert record.getMessage() == "Request body exceeds size limit"
    assert record.max_body_bytes == LIMIT
    assert record.path == "/echo-raw"
    assert BODY_MARKER not in str(record.__dict__)
