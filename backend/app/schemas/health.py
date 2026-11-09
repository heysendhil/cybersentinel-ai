"""Health and readiness response schemas."""

from typing import Literal

from pydantic import BaseModel

CheckStatus = Literal["ok", "failed"]


class HealthResponse(BaseModel):
    """Process-level health: the application is running and able to answer requests."""

    status: Literal["ok"]
    service: str


class ReadinessResponse(BaseModel):
    """Readiness: only checks for dependencies that exist today are reported.

    Each key in `checks` is a real check that can fail. A dependency not yet implemented is absent
    from `checks` entirely, rather than reported as healthy.
    """

    status: Literal["ready", "not_ready"]
    checks: dict[str, CheckStatus]
