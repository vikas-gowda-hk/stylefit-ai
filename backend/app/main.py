"""StyleFit AI API."""

from __future__ import annotations

import asyncio
import contextlib
import logging
from collections.abc import AsyncIterator

from fastapi import FastAPI, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.ai.registry import get_provider_state
from app.api.routes import admin, auth, catalogue, recommendations, shopping, tryon, users
from app.core.config import get_settings
from app.core.database import get_engine, get_session_factory
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging
from app.middleware.http import RequestContextMiddleware
from app.services import tryon as tryon_service

logger = logging.getLogger("stylefit")
MAINTENANCE_INTERVAL = 3600


def _maintain() -> None:
    with get_session_factory()() as db:
        closed, purged = tryon_service.close_stale_sessions(db), tryon_service.purge_expired(db)
    if closed or purged:
        logger.info("Maintenance: closed %d interrupted and deleted %d expired try-ons", closed, purged)


async def _maintenance_loop() -> None:
    """Enforce photo retention hourly. A database outage must not stop the loop."""
    while True:
        try:
            await run_in_threadpool(_maintain)
        except SQLAlchemyError:
            logger.warning("Maintenance skipped: the database is not available", exc_info=True)
        await asyncio.sleep(MAINTENANCE_INTERVAL)


@contextlib.asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    state = get_provider_state()
    logger.info(
        "Starting %s (%s); try-on provider: %s",
        settings.app_name,
        settings.environment,
        state.provider.name if state.provider else f"off ({state.reason})",
    )
    task = asyncio.create_task(_maintenance_loop()) if settings.environment != "test" else None
    yield
    if task:
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level, settings.log_json)
    app = FastAPI(
        title="StyleFit AI API",
        version="1.0.0",
        lifespan=lifespan,
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json",
        description="Fashion shop with AI virtual try-on. Sign in at `/api/auth/login`, then press Authorize and paste the access token.",
    )
    app.add_middleware(RequestContextMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
        expose_headers=["X-Request-ID", "Retry-After"],
    )
    register_exception_handlers(app)
    for module in (auth, users, catalogue, shopping, tryon, recommendations, admin):
        app.include_router(module.router)

    @app.get("/health", tags=["Health"])
    def health(response: Response) -> dict[str, str]:
        """Liveness and database check for the hosting platform. AI status never affects it."""
        try:
            with get_engine().connect() as connection:
                connection.execute(text("SELECT 1"))
        except SQLAlchemyError:
            logger.exception("Health check failed")
            response.status_code = 503
            return {"status": "unhealthy", "database": "unreachable"}
        return {
            "status": "ok",
            "database": "ok",
            "virtual_tryon": "configured" if get_provider_state().provider else "not_configured",
        }

    return app


app = create_app()
