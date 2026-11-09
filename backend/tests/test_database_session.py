"""Unit tests for P2-T02: SQLAlchemy engine, declarative Base, session factory and the FastAPI
database-session dependency (app/db/base.py, app/db/session.py).

None of these need a real PostgreSQL server: SQLAlchemy engines and sessions are lazy, so building
one, inspecting it, and opening/closing a session that never issues a query never connects. The one
place this suite would need a real database — actually running a query — is deliberately left to
tests/integration/test_sqlalchemy_connectivity.py, which skips itself when one isn't reachable.
"""

from unittest.mock import MagicMock

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Engine, Integer
from sqlalchemy.orm import Session, mapped_column, sessionmaker

from app.core.config import Settings
from app.db.base import Base
from app.db.session import create_db_engine, get_db, get_engine, get_session_factory

UNROUTABLE_HOST = "192.0.2.1"  # RFC 5737 documentation range; guaranteed never to answer

# ---------------------------------------------------------------- configuration


def test_engine_accepts_the_configured_database_url():
    settings = Settings(db_host="db.internal", db_port=6543, db_name="other", db_user="svc", db_password="x")
    engine = create_db_engine(settings)
    assert str(engine.url) == settings.database_url.replace("x", "***")


def test_engine_accepts_default_configuration():
    # Settings() alone (no explicit db_password) must still produce a usable engine — covers the
    # common "nothing overridden yet" case, not just an explicitly-configured one.
    engine = create_db_engine(Settings())
    assert engine.dialect.name == "postgresql"


# ---------------------------------------------------------------- engine


def test_create_db_engine_returns_a_sqlalchemy_engine():
    engine = create_db_engine(Settings(db_password="test-only-value"))
    assert isinstance(engine, Engine)


def test_engine_dialect_is_postgresql():
    engine = create_db_engine(Settings(db_password="test-only-value"))
    assert engine.dialect.name == "postgresql"
    assert engine.driver == "psycopg"


def test_engine_uses_the_configured_host_and_port():
    settings = Settings(db_host="db.internal", db_port=6543, db_name="other", db_user="svc", db_password="x")
    engine = create_db_engine(settings)
    assert engine.url.host == "db.internal"
    assert engine.url.port == 6543
    assert engine.url.database == "other"
    assert engine.url.username == "svc"


def test_engine_construction_never_connects():
    # An unroutable host would hang or fail if this actually tried to connect; construction alone
    # must return immediately regardless.
    engine = create_db_engine(Settings(db_host=UNROUTABLE_HOST, db_password="test-only-value"))
    assert isinstance(engine, Engine)


def test_engine_does_not_expose_the_password_via_str_or_repr():
    settings = Settings(db_password="hunter2-test-value")
    engine = create_db_engine(settings)
    assert "hunter2-test-value" not in str(engine)
    assert "hunter2-test-value" not in repr(engine)
    assert "hunter2-test-value" not in str(engine.url)
    assert "hunter2-test-value" not in repr(engine.url)
    assert "***" in str(engine)  # SQLAlchemy's own masking placeholder, confirming it's active


def test_engine_sql_logging_is_disabled_by_default():
    engine = create_db_engine(Settings(db_password="test-only-value"))
    assert engine.echo is False


def test_engine_has_pre_ping_enabled_for_reliability():
    # SQLAlchemy has no public accessor for this; _pre_ping is the documented, stable (if private)
    # attribute the project itself would use to verify it — accepted as the pragmatic choice here.
    engine = create_db_engine(Settings(db_password="test-only-value"))
    assert engine.pool._pre_ping is True


def test_get_engine_is_cached_and_shared():
    first = get_engine()
    second = get_engine()
    assert first is second


def test_get_engine_rebuilds_after_cache_clear():
    first = get_engine()
    get_engine.cache_clear()
    second = get_engine()
    assert first is not second
    second.dispose()


# ---------------------------------------------------------------- declarative Base


def test_base_is_a_declarative_base_class():
    # Subclassing must work the way a future domain model will use it, without actually keeping one
    # around afterwards.
    class _Throwaway(Base):
        __tablename__ = "_p2_t02_throwaway_probe"
        id = mapped_column(Integer, primary_key=True)

    assert "_p2_t02_throwaway_probe" in Base.metadata.tables
    Base.metadata.remove(Base.metadata.tables["_p2_t02_throwaway_probe"])
    del _Throwaway


def test_base_metadata_has_no_domain_tables():
    # The actual, lasting assertion for this task: nothing in app/db/base.py itself defines a table.
    assert dict(Base.metadata.tables) == {}


# ---------------------------------------------------------------- session factory


def test_get_session_factory_returns_a_sessionmaker():
    factory = get_session_factory(create_db_engine(Settings(db_password="test-only-value")))
    assert isinstance(factory, sessionmaker)


def test_session_factory_creates_a_session():
    factory = get_session_factory(create_db_engine(Settings(db_password="test-only-value")))
    session = factory()
    try:
        assert isinstance(session, Session)
    finally:
        session.close()


def test_session_factory_is_not_autoflush():
    factory = get_session_factory(create_db_engine(Settings(db_password="test-only-value")))
    session = factory()
    try:
        assert session.autoflush is False
    finally:
        session.close()


def test_session_closes_without_a_real_connection():
    # Proves closing is always safe, even for a session that never did anything — not just the happy
    # "used it, then closed it" path.
    factory = get_session_factory(create_db_engine(Settings(db_host=UNROUTABLE_HOST, db_password="x")))
    session = factory()
    session.close()  # must not raise


def test_session_factory_defaults_to_the_shared_engine():
    factory = get_session_factory()
    assert factory.kw["bind"] is get_engine()


def test_each_call_creates_an_independent_session():
    factory = get_session_factory(create_db_engine(Settings(db_password="test-only-value")))
    a, b = factory(), factory()
    try:
        assert a is not b
    finally:
        a.close()
        b.close()


# ---------------------------------------------------------------- get_db (FastAPI dependency), driven directly


def test_get_db_yields_a_session():
    gen = get_db()
    session = next(gen)
    assert isinstance(session, Session)
    gen.close()  # equivalent to the generator reaching its end normally


def test_get_db_closes_the_session_on_normal_completion(monkeypatch):
    fake_session = MagicMock(spec=Session)
    monkeypatch.setattr("app.db.session.get_session_factory", lambda: lambda: fake_session)

    gen = get_db()
    next(gen)
    with pytest.raises(StopIteration):
        next(gen)  # drive the generator past its single yield, like FastAPI does on request success

    fake_session.close.assert_called_once()
    fake_session.rollback.assert_not_called()


def test_get_db_rolls_back_and_closes_then_reraises_on_exception(monkeypatch):
    fake_session = MagicMock(spec=Session)
    monkeypatch.setattr("app.db.session.get_session_factory", lambda: lambda: fake_session)

    gen = get_db()
    next(gen)

    class _Boom(Exception):
        pass

    with pytest.raises(_Boom):
        gen.throw(_Boom("simulated failure inside a route"))

    fake_session.rollback.assert_called_once()
    fake_session.close.assert_called_once()


def test_get_db_does_not_commit_on_success(monkeypatch):
    # Deliberate: no domain logic exists yet with a reason to commit — see get_db's docstring.
    fake_session = MagicMock(spec=Session)
    monkeypatch.setattr("app.db.session.get_session_factory", lambda: lambda: fake_session)

    gen = get_db()
    next(gen)
    with pytest.raises(StopIteration):
        next(gen)

    fake_session.commit.assert_not_called()


# ---------------------------------------------------------------- get_db through real FastAPI wiring


def test_get_db_works_as_a_real_fastapi_dependency():
    app = FastAPI()
    received: dict[str, object] = {}

    @app.get("/probe")
    def probe(session: Session = Depends(get_db)) -> dict[str, bool]:
        received["session"] = session
        received["is_active_before_response"] = session.is_active
        return {"ok": True}

    response = TestClient(app).get("/probe")
    assert response.status_code == 200
    assert response.json() == {"ok": True}
    assert isinstance(received["session"], Session)
    assert received["is_active_before_response"] is True


def test_get_db_session_is_closed_after_the_request_completes():
    app = FastAPI()
    sessions: list[Session] = []

    @app.get("/probe")
    def probe(session: Session = Depends(get_db)) -> dict[str, bool]:
        sessions.append(session)
        return {"ok": True}

    TestClient(app).get("/probe")
    # A closed Session detaches its connection; there is no public "is_closed" flag pre-2.1, so the
    # documented, reliable signal is that it no longer has a transaction in progress.
    assert sessions[0].get_transaction() is None


def test_get_db_propagates_route_exceptions_rather_than_swallowing_them():
    app = FastAPI()

    @app.get("/boom")
    def boom(session: Session = Depends(get_db)) -> None:
        raise RuntimeError("deliberate failure to prove get_db does not swallow it")

    with pytest.raises(RuntimeError, match="deliberate failure"):
        TestClient(app, raise_server_exceptions=True).get("/boom")
