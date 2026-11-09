"""Integration test for P2-T01: a real PostgreSQL connection.

Separate from the unit suite (tests/test_database_connection.py, tests/test_database_config.py),
which never need a real database. This one does, and skips itself with a clear reason when it can't
find one — so plain `pytest` keeps working with no setup, while this test still provides genuine
verification when PostgreSQL is actually available.

How to run this for real:

    docker compose up -d postgres
    # wait for it to report healthy: docker compose ps
    cd backend && pytest tests/integration/test_database_connectivity.py -v

Settings() reads DB_* from the environment the same way the application does, so the defaults here
(localhost:5432, user/db "cybersentinel") match docker-compose.yml's postgres service out of the box;
override via environment variables (or a backend/.env) to point at a different instance.
"""

import psycopg
import pytest

from app.core.config import Settings
from app.db.connection import check_database_connection


@pytest.fixture(scope="module")
def live_settings() -> Settings:
    settings = Settings()
    if not check_database_connection(settings, timeout=2):
        pytest.skip(
            f"PostgreSQL not reachable at {settings.db_host}:{settings.db_port} "
            f"(database={settings.db_name!r}, user={settings.db_user!r}). "
            "Start it with `docker compose up -d postgres` and wait for it to become healthy, "
            "then re-run: pytest tests/integration/test_database_connectivity.py -v"
        )
    return settings


def _connect(settings: Settings) -> psycopg.Connection:
    return psycopg.connect(
        host=settings.db_host,
        port=settings.db_port,
        dbname=settings.db_name,
        user=settings.db_user,
        password=settings.db_password.get_secret_value() if settings.db_password else None,
        connect_timeout=2,
    )


def test_check_database_connection_reports_true_against_a_real_server(live_settings):
    assert check_database_connection(live_settings) is True


def test_can_run_a_trivial_query(live_settings):
    with _connect(live_settings) as conn, conn.cursor() as cursor:
        cursor.execute("SELECT 1")
        assert cursor.fetchone() == (1,)


def test_connects_to_the_configured_database(live_settings):
    with _connect(live_settings) as conn, conn.cursor() as cursor:
        cursor.execute("SELECT current_database()")
        assert cursor.fetchone() == (live_settings.db_name,)


def test_server_is_actually_postgresql(live_settings):
    with _connect(live_settings) as conn, conn.cursor() as cursor:
        cursor.execute("SELECT version()")
        (version,) = cursor.fetchone()
        assert "PostgreSQL" in version


def test_check_database_connection_reports_false_against_the_wrong_password(live_settings):
    # Proves the check is a real auth'd connection, not just "is the port open". Built via the
    # constructor, not model_copy(update=...), which would bypass SecretStr coercion and leave
    # db_password as a plain str (no .get_secret_value()) instead of a SecretStr.
    wrong = Settings(
        db_host=live_settings.db_host,
        db_port=live_settings.db_port,
        db_name=live_settings.db_name,
        db_user=live_settings.db_user,
        db_password="definitely-the-wrong-password",
    )
    assert check_database_connection(wrong, timeout=2) is False
