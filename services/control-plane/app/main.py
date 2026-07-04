"""Application factory."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI

from app import __version__
from app.api import deployments, health, services
from app.config import Settings, get_settings
from app.deployer import Deployer, DeploymentWorker, DryRunDeployer, GitHubGitOpsDeployer
from app.errors import install_error_handlers
from app.health import HealthRegistry
from app.logging import configure_logging
from app.metrics import PrometheusMiddleware
from app.metrics import router as metrics_router
from app.middleware import RequestContextMiddleware
from app.store import InMemoryRepository

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    logger.info("control plane starting", extra={"version": __version__})
    settings: Settings = app.state.settings
    http_client: httpx.AsyncClient | None = None
    deployer: Deployer = DryRunDeployer()
    if settings.deployer == "github":
        if settings.github_token is None:
            raise RuntimeError("CP_GITHUB_TOKEN is required when CP_DEPLOYER=github")
        http_client = httpx.AsyncClient(
            base_url=settings.github_api_url,
            headers={
                "Authorization": f"Bearer {settings.github_token.get_secret_value()}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            },
            timeout=httpx.Timeout(10.0),
        )
        deployer = GitHubGitOpsDeployer(
            http_client,
            repository=settings.gitops_repository,
            branch=settings.gitops_branch,
            path_template=settings.gitops_values_path,
        )
    # Tests may pre-install a worker with a fake deployer.
    if getattr(app.state, "worker", None) is None:
        app.state.worker = DeploymentWorker(app.state.repository, deployer)
    app.state.worker.start()

    yield

    # On SIGTERM Kubernetes removes the pod from endpoints asynchronously;
    # failing readiness first shortens the window where traffic still arrives.
    app.state.health.draining = True
    await app.state.worker.stop()
    if http_client is not None:
        await http_client.aclose()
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
    app.state.worker = None
    app.state.health = HealthRegistry()
    app.state.health.register("repository", app.state.repository.ping)
    # Middleware runs in reverse order of registration: request context is
    # outermost so metrics and handlers see the request ID.
    app.add_middleware(PrometheusMiddleware)
    app.add_middleware(RequestContextMiddleware)
    install_error_handlers(app)
    app.include_router(metrics_router)
    app.include_router(health.router)
    app.include_router(services.router)
    app.include_router(deployments.router)

    @app.get("/", include_in_schema=False)
    def root() -> dict[str, str]:
        return {"service": settings.app_name, "version": __version__}

    return app


app = create_app()
