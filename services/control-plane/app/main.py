"""Application factory."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import __version__
from app.api import deployments, health, services
from app.config import Settings, get_settings
from app.health import HealthRegistry
from app.logging import configure_logging
from app.middleware import RequestContextMiddleware
from app.store import InMemoryRepository

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    logger.info("control plane starting", extra={"version": __version__})
    yield
    # On SIGTERM Kubernetes removes the pod from endpoints asynchronously;
    # failing readiness first shortens the window where traffic still arrives.
    app.state.health.draining = True
    logger.info("control plane shutting down")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level, settings.app_name, settings.environment)

    app = FastAPI(
        title="Platform Control Plane",
        version=__version__,
        description="Service catalog and deployment orchestration for the internal platform.",
        docs_url="/docs" if settings.docs_enabled else None,
        redoc_url=None,
        openapi_url="/openapi.json" if settings.docs_enabled else None,
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.repository = InMemoryRepository()
    app.state.health = HealthRegistry()
    app.state.health.register("repository", app.state.repository.ping)
    app.add_middleware(RequestContextMiddleware)
    app.include_router(health.router)
    app.include_router(services.router)
    app.include_router(deployments.router)

    @app.get("/", include_in_schema=False)
    def root() -> dict[str, str]:
        return {"service": settings.app_name, "version": __version__}

    return app


app = create_app()
