"""Unit tests for P2-T01: app.db.connection.check_database_connection.

These test the *failure* path only, deterministically and without a real PostgreSQL server: pointing
at a closed port / unroutable address fails reliably, on any machine, with no Docker involved. The
*success* path (a real server actually answering) is covered by
tests/integration/test_database_connectivity.py, which needs a running PostgreSQL and is skipped
automatically when one isn't reachable.

timeout is always an int here deliberately: libpq's connect_timeout only accepts whole seconds and a
fractional value is silently treated as "no timeout" (confirmed empirically — see app/db/connection.py
for the full explanation), so a float would make several of these tests hang instead of fail.
"""

import time

from app.core.config import Settings
from app.db.connection import _as_connect_timeout, check_database_connection

# 192.0.2.0/24 is reserved for documentation (RFC 5737): guaranteed to be non-routable, so a
# connection attempt reliably times out instead of racing a real server that might exist elsewhere.
UNROUTABLE_HOST = "192.0.2.1"


def test_returns_false_for_a_closed_port():
    # No wait involved: the OS refuses the connection immediately.
    settings = Settings(db_host="127.0.0.1", db_port=1, db_password="test-only-value")
    assert check_database_connection(settings, timeout=1) is False


def test_returns_false_for_an_unresolvable_host():
    # No wait involved: DNS resolution fails immediately.
    settings = Settings(db_host="this-host-does-not-exist.invalid", db_password="test-only-value")
    assert check_database_connection(settings, timeout=1) is False


def test_never_raises_never_hangs_against_an_unroutable_host():
    # Combines three properties against the one genuinely slow case this module has (an unroutable
    # address, which — unlike a closed port or a bad hostname — can't fail fast): returns False, does
    # not raise, and is actually bounded in time. That last part is not a formality: this test would
    # have failed outright (hanging for minutes, not seconds) before DEFAULT_CONNECT_TIMEOUT_SECONDS
    # was fixed to be an int — see app/db/connection.py's comment on why. Kept as one test, not three,
    # so this file only pays the ~2s libpq connect_timeout floor once.
    settings = Settings(db_host=UNROUTABLE_HOST, db_password="test-only-value")
    started = time.monotonic()
    try:
        result = check_database_connection(settings, timeout=1)
    except Exception as exc:  # intentionally broad: proving *nothing* escapes
        raise AssertionError(f"check_database_connection raised {exc!r} instead of returning False") from exc
    elapsed = time.monotonic() - started
    assert result is False
    assert elapsed < 10.0


def test_works_without_a_password_configured():
    # db_password is optional (see app/core/config.py); the check must still run (and fail cleanly
    # against a closed port) rather than raising when there is no password to read.
    settings = Settings(db_host="127.0.0.1", db_port=1, db_password=None)
    assert check_database_connection(settings, timeout=1) is False


def test_connect_timeout_is_clamped_to_never_silently_disable_itself():
    # 0 (or a negative value) passed to libpq means "no timeout" — defend against ever doing that
    # by accident, e.g. via a future caller computing a timeout that comes out to 0.
    assert _as_connect_timeout(0) >= 1
    assert _as_connect_timeout(-5) >= 1
    assert _as_connect_timeout(5) == 5
