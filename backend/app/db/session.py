"""SQLAlchemy engine, session factory and the FastAPI database-session dependency.

Deliberately separate from app/db/connection.py (P2-T01): that module is a plain-psycopg PostgreSQL
*availability* check used by /ready (app/services/readiness.py) and stays exactly as it is — this
module is the application's actual SQLAlchemy access infrastructure, for a later task's domain models
to use. Both read the same Settings.database_url; neither depends on the other, and neither should.

No domain models, no table creation, no Alembic/migrations here — see app/db/base.py for the (empty)
declarative Base those belong to.
"""

import logging
from collections.abc import Generator
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)


def create_db_engine(settings: Settings) -> Engine:
    """Build a SQLAlchemy engine for the given settings.

    A plain function, not the cached singleton below, so callers — tests especially — can build an
    engine for any Settings/URL without touching the application's shared default engine or its cache.

    Never connects and never raises for an unreachable database: SQLAlchemy engines are lazy, so
    construction only parses the URL and configures the (not-yet-opened) connection pool. The first
    actual connection attempt happens when a session is used.

    pool_pre_ping is the one non-default setting: it makes the pool test a connection is still alive
    before handing it out, transparently replacing one that's gone stale (e.g. the database container
    restarted) rather than surfacing a confusing error on first use. That's a reliability default, not
    performance tuning — pool size, overflow and timeout are intentionally left at SQLAlchemy's own
    defaults rather than tuned here (there is no traffic pattern yet to tune for).

    echo is always False: never enable verbose SQL logging by default (it would log full query text
    and bound parameter values — not appropriate as a default even before any domain model exists).
    """
    return create_engine(settings.database_url, pool_pre_ping=True, echo=False)


@lru_cache
def get_engine() -> Engine:
    """The application's shared engine, built from the current cached Settings.

    Cached the same way get_settings() is (app/core/config.py), and cleared the same way —
    get_engine.cache_clear() — because an Engine owns a real connection pool and is meant to be
    created once and shared, not recreated per request or per session. Tests that change DB_* settings
    must clear this cache too; backend/tests/conftest.py's isolation fixture already does.
    """
    return create_db_engine(get_settings())


def get_session_factory(engine: Engine | None = None) -> sessionmaker[Session]:
    """A sessionmaker bound to an engine (the shared get_engine() one by default).

    autocommit is off (SQLAlchemy 2.x default; named here for clarity) and autoflush is off too, so
    nothing is sent to the database until a caller explicitly asks — predictable, not something that
    happens as a side effect of an unrelated read.
    """
    return sessionmaker(bind=engine or get_engine(), autoflush=False, expire_on_commit=True)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency: yields one Session per request/call, always closed afterwards.

    No domain logic exists yet to have a stake in auto-committing, so this deliberately does not
    commit on successful completion — that's left to whatever future endpoint/service actually
    changes data, so a read-only path never pays for (or risks) an unnecessary commit. On an
    unhandled exception the session is rolled back *before* closing, so a failed request never
    leaves a dangling transaction on the connection returned to the pool — then the exception is
    re-raised unchanged; it is never swallowed here.
    """
    session = get_session_factory()()
    try:
        yield session
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
