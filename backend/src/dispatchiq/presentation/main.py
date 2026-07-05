"""FastAPI application entrypoint."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from dispatchiq.infrastructure.config import get_settings
from dispatchiq.infrastructure.observability.logging import configure_logging, get_logger
from dispatchiq.presentation.api.v1 import health, jobs, metrics, routes, dispatch, gdpr
from dispatchiq.presentation.middleware.pii_correlation import PIICorrelationMiddleware


configure_logging()
log = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):  # type: ignore[no-untyped-def]
    settings = get_settings()
    log.info("dispatchiq.starting", env=settings.env)
    yield
    log.info("dispatchiq.shutting_down")


def create_app() -> FastAPI:
    app = FastAPI(
        title="DispatchIQ API",
        version="0.1.0",
        description="AI dispatch and route optimizer.",
        lifespan=lifespan,
    )
    app.add_middleware(PIICorrelationMiddleware)
    app.include_router(health.router)
    app.include_router(metrics.router)
    app.include_router(jobs.router)
    app.include_router(routes.router)
    app.include_router(dispatch.router)
    app.include_router(gdpr.router)
    return app


app = create_app()
