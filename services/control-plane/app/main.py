"""Application factory."""

from fastapi import FastAPI

from app import __version__
from app.config import Settings, get_settings
from app.logging import configure_logging
from app.middleware import RequestContextMiddleware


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
    )
    app.state.settings = settings
    app.add_middleware(RequestContextMiddleware)

    @app.get("/", include_in_schema=False)
    def root() -> dict[str, str]:
        return {"service": settings.app_name, "version": __version__}

    return app


app = create_app()
