"""Unversioned operational endpoints for probes: /health and /ready."""

from fastapi import APIRouter, Request, Response
from fastapi.responses import JSONResponse

from app.schemas.health import HealthResponse, ReadinessResponse
from app.services.readiness import check_readiness

router = APIRouter(tags=["health"])

NO_STORE = {"Cache-Control": "no-store"}


@router.get("/health", response_model=HealthResponse, summary="Liveness check")
def get_health(request: Request, response: Response) -> HealthResponse:
    """The process is up and serving requests. Does not check any dependency."""
    response.headers.update(NO_STORE)
    return HealthResponse(status="ok", service=request.app.state.settings.app_name)


@router.get(
    "/ready",
    response_model=ReadinessResponse,
    responses={503: {"model": ReadinessResponse, "description": "Not ready to serve requests"}},
    summary="Readiness check",
)
def get_ready(request: Request) -> JSONResponse:
    """Ready once startup has completed, configuration and logging are in place, and the database
    is reachable."""
    checks = check_readiness(request.app)
    ready = all(result == "ok" for result in checks.values())
    body = ReadinessResponse(status="ready" if ready else "not_ready", checks=checks)
    return JSONResponse(body.model_dump(), status_code=200 if ready else 503, headers=NO_STORE)
