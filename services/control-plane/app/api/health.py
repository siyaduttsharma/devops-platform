"""Kubernetes liveness and readiness probes."""

from fastapi import APIRouter, Request, Response, status
from pydantic import BaseModel

from app import __version__

router = APIRouter(tags=["health"])


class LivenessResponse(BaseModel):
    status: str
    version: str


class CheckStatus(BaseModel):
    name: str
    healthy: bool
    duration_ms: float
    error: str | None = None


class ReadinessResponse(BaseModel):
    status: str
    checks: list[CheckStatus]


@router.get("/healthz", response_model=LivenessResponse)
async def liveness() -> LivenessResponse:
    return LivenessResponse(status="ok", version=__version__)


@router.get(
    "/readyz",
    response_model=ReadinessResponse,
    responses={503: {"model": ReadinessResponse}},
)
async def readiness(request: Request, response: Response) -> ReadinessResponse:
    registry = request.app.state.health
    if registry.draining:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return ReadinessResponse(status="draining", checks=[])

    results = await registry.run_all()
    healthy = all(r.healthy for r in results)
    if not healthy:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return ReadinessResponse(
        status="ok" if healthy else "unavailable",
        checks=[CheckStatus(**r.__dict__) for r in results],
    )
