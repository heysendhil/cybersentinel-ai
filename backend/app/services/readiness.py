"""Readiness checks for the dependencies that exist in the current phase.

Add a check here only when the dependency it verifies really exists. Never report an unimplemented
dependency as healthy.
"""

from fastapi import FastAPI

from app.core.config import Settings
from app.core.logging_config import is_logging_configured
from app.db.connection import check_database_connection
from app.schemas.health import CheckStatus


def _status(passed: bool) -> CheckStatus:
    return "ok" if passed else "failed"


def check_readiness(app: FastAPI) -> dict[str, CheckStatus]:
    settings = getattr(app.state, "settings", None)
    configuration_ok = isinstance(settings, Settings)
    return {
        # False until lifespan startup finishes and again once shutdown begins.
        "startup": _status(bool(getattr(app.state, "startup_complete", False))),
        "configuration": _status(configuration_ok),
        "logging": _status(is_logging_configured()),
        # Without valid configuration there's nothing to connect with, so this can't be "ok" either —
        # not a separate failure, just the direct consequence of the configuration check already
        # failing. check_database_connection itself never raises (see app/db/connection.py).
        "database": _status(configuration_ok and check_database_connection(settings)),
    }
