"""PostgreSQL connectivity check.

Deliberately minimal: a direct psycopg connection and a trivial query, with no SQLAlchemy engine,
session or declarative base. Those are later work (P2-T02) — this module exists only to let readiness
(app/services/readiness.py) answer "is the database reachable right now?", which it needs today.
"""

import logging

import psycopg

from app.core.config import Settings

logger = logging.getLogger(__name__)

# libpq's connect_timeout is documented as whole seconds only; a fractional value (e.g. a bare
# Python float passed straight through) fails to parse and is silently treated as 0 — "wait
# indefinitely" — which turns this into a multi-minute hang against an unreachable host instead of a
# bounded check. Confirmed empirically while writing this module. timeout is kept as `int` for that
# reason, not merely for style, and _as_connect_timeout() below still clamps defensively: libpq also
# documents that values below 2 are "probably not reliable" and may themselves be rounded up to 2.
DEFAULT_CONNECT_TIMEOUT_SECONDS = 2


def _as_connect_timeout(timeout: int) -> int:
    return max(1, timeout)


def check_database_connection(settings: Settings, timeout: int = DEFAULT_CONNECT_TIMEOUT_SECONDS) -> bool:
    """Attempt a real, short-lived connection and a trivial query. Never raises.

    Returns True only if a connection was established and the query succeeded. Any failure (wrong
    credentials, unreachable host, database not yet created, timeout, ...) returns False. The
    exception itself is logged at debug level with the connection target but never the password
    (psycopg.Error / connection string reprs do not include it; logging_config's redaction is a
    second layer of defense, not relied on here as the only one).
    """
    try:
        with (
            psycopg.connect(
                host=settings.db_host,
                port=settings.db_port,
                dbname=settings.db_name,
                user=settings.db_user,
                password=settings.db_password.get_secret_value() if settings.db_password else None,
                connect_timeout=_as_connect_timeout(timeout),
            ) as conn,
            conn.cursor() as cursor,
        ):
            cursor.execute("SELECT 1")
            cursor.fetchone()
        return True
    except psycopg.Error:
        logger.debug(
            "Database connectivity check failed",
            exc_info=True,
            extra={"db_host": settings.db_host, "db_port": settings.db_port},
        )
        return False
