"""Integration test for P2-T02: SQLAlchemy can actually reach PostgreSQL.

Separate from the unit suite (tests/test_database_session.py), which never needs a real database.
This one does, and skips itself with a clear reason when it can't find one — so plain `pytest` keeps
working with no setup. Mirrors tests/integration/test_database_connectivity.py's (P2-T01) structure;
that file proves the plain-psycopg check works, this one proves the SQLAlchemy layer built on top of
it does too. Deliberately does not create any table — see app/db/base.py and the task scope.

How to run this for real:

    docker compose up -d postgres
    # wait for it to report healthy: docker compose ps
    cd backend && pytest tests/integration/test_sqlalchemy_connectivity.py -v
"""

import pytest
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.base import Base
from app.db.connection import check_database_connection
from app.db.session import create_db_engine, get_db, get_engine, get_session_factory


@pytest.fixture(scope="module")
def live_settings() -> Settings:
    settings = Settings()
    if not check_database_connection(settings, timeout=2):
        pytest.skip(
            f"PostgreSQL not reachable at {settings.db_host}:{settings.db_port} "
            f"(database={settings.db_name!r}, user={settings.db_user!r}). "
            "Start it with `docker compose up -d postgres` and wait for it to become healthy, "
            "then re-run: pytest tests/integration/test_sqlalchemy_connectivity.py -v"
        )
    return settings


@pytest.fixture
def live_session(live_settings: Settings):
    engine = create_db_engine(live_settings)
    session = get_session_factory(engine)()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def test_engine_connects_through_sqlalchemy(live_settings):
    engine = create_db_engine(live_settings)
    try:
        with engine.connect() as conn:
            assert conn.execute(text("SELECT 1")).scalar() == 1
    finally:
        engine.dispose()


def test_session_can_run_select_1(live_session: Session):
    assert live_session.execute(text("SELECT 1")).scalar() == 1


def test_session_connects_to_the_configured_database(live_session: Session, live_settings: Settings):
    result = live_session.execute(text("SELECT current_database()")).scalar()
    assert result == live_settings.db_name


def test_get_db_dependency_works_against_a_real_database(live_settings: Settings, monkeypatch):
    # Prove the actual FastAPI dependency (not just create_db_engine/get_session_factory directly)
    # against a real server, the same way a later task's endpoint will use it. Patched where
    # get_settings is *looked up* (app.db.session's own imported name), not where it's defined
    # (app.core.config) — patching the latter would leave app.db.session's already-bound reference
    # untouched.
    monkeypatch.setattr("app.db.session.get_settings", lambda: live_settings)
    get_engine.cache_clear()
    try:
        gen = get_db()
        session = next(gen)
        try:
            assert session.execute(text("SELECT 1")).scalar() == 1
        finally:
            gen.close()
    finally:
        get_engine.cache_clear()


def test_wrong_password_fails_through_sqlalchemy_too(live_settings: Settings):
    # P2-T01's equivalent proves this for plain psycopg; this confirms the SQLAlchemy engine (a
    # different code path/driver wrapper) enforces the same real authentication, not a bypass.
    wrong = Settings(
        db_host=live_settings.db_host,
        db_port=live_settings.db_port,
        db_name=live_settings.db_name,
        db_user=live_settings.db_user,
        db_password="definitely-the-wrong-password",
    )
    engine = create_db_engine(wrong)
    try:
        with pytest.raises(OperationalError), engine.connect():
            pass
    finally:
        engine.dispose()


def test_no_tables_were_created_in_the_database(live_session: Session):
    # The concrete, database-level proof behind "do not create tables": nothing in this task's code
    # path ever calls Base.metadata.create_all, so the public schema has exactly what a fresh
    # postgres:17-alpine container starts with — nothing of ours.
    existing = (
        live_session.execute(text("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'"))
        .scalars()
        .all()
    )
    assert existing == []
    assert dict(Base.metadata.tables) == {}
