"""FastAPI application factory."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.health import router as health_router
from app.api.router import api_router
from app.core.config import Settings, get_settings
from app.core.error_handlers import register_exception_handlers
from app.core.logging_config import configure_logging
from app.core.request_id import RequestIDMiddleware
from app.core.request_size import RequestSizeLimitMiddleware
from app.schemas.error import ErrorResponse

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        # Only non-sensitive configuration is logged at startup (never secrets or connection details).
        logger.info(
            "Starting %s",
            settings.app_name,
            extra={
                "version": settings.app_version,
                "environment": settings.app_env,
                "debug": settings.app_debug,
                "log_level": settings.log_level,
                "log_format": settings.log_format,
                "cors_origin_count": len(settings.cors_origins),
            },
        )
        app.state.startup_complete = True
        yield
        app.state.startup_complete = False
        logger.info("Stopping %s", settings.app_name)

    app = FastAPI(
        title=settings.app_name,
        description=settings.app_description,
        version=settings.app_version,
        # Starlette's `debug=True` returns tracebacks to clients and bypasses the 500 handler, so
        # settings.app_debug is intentionally NOT passed to FastAPI.
        lifespan=lifespan,
        responses={
            413: {"model": ErrorResponse, "description": "Request body too large"},
            422: {"model": ErrorResponse, "description": "Validation error"},
            500: {"model": ErrorResponse, "description": "Unexpected server error"},
        },
    )
    register_exception_handlers(app)
    app.state.settings = settings
    app.state.startup_complete = False  # set by the lifespan; drives /ready

    # Innermost of the user middleware, so a 413 still passes through CORS and gets the request ID.
    app.add_middleware(RequestSizeLimitMiddleware, max_body_bytes=settings.max_request_body_bytes)

    # CORS is opt-in via configuration; no origins are allowed by default.
    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_credentials=False,
            allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
            allow_headers=["Authorization", "Content-Type"],
        )

    # Added last so it is the outermost user middleware and every response carries the request ID.
    app.add_middleware(RequestIDMiddleware)

    app.include_router(health_router)  # unversioned probe endpoints
    app.include_router(api_router, prefix=settings.api_v1_prefix)
    return app
