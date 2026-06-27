"""Deployment trigger endpoints.

Triggering a deployment records intent and returns 202; the rollout itself
is performed asynchronously by the deployer (GitOps commit + Argo Rollouts).
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from app.dependencies import get_repository
from app.models import (
    Deployment,
    DeploymentRequest,
    DeploymentStatus,
    DeploymentStrategy,
    Environment,
    Tier,
)
from app.security import Principal, require_principal
from app.store import ConflictError, NotFoundError, Repository

router = APIRouter(prefix="/api/v1", tags=["deployments"])

Repo = Annotated[Repository, Depends(get_repository)]


@router.post(
    "/services/{name}/deployments",
    response_model=Deployment,
    status_code=status.HTTP_202_ACCEPTED,
)
async def trigger_deployment(
    name: str,
    body: DeploymentRequest,
    repo: Repo,
    request: Request,
    principal: Principal,
) -> Deployment:
    try:
        service = await repo.get_service(name)
    except NotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc

    if body.environment not in service.environments:
        raise HTTPException(
            422,
            f"service '{name}' is not enabled for environment '{body.environment}'",
        )

    # Change policy: business-critical services must use progressive delivery in prod.
    if (
        body.environment == Environment.PROD
        and service.tier in {Tier.CRITICAL, Tier.HIGH}
        and body.strategy != DeploymentStrategy.CANARY
    ):
        raise HTTPException(
            422,
            f"{service.tier} tier services must use the canary strategy in prod",
        )

    try:
        deployment = await repo.create_deployment(name, body, requested_by=principal)
    except ConflictError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
    await request.app.state.worker.submit(deployment.id)
    return deployment


@router.get("/services/{name}/deployments", response_model=list[Deployment])
async def list_deployments(
    name: str, repo: Repo, limit: Annotated[int, Query(ge=1, le=100)] = 20
) -> list[Deployment]:
    try:
        await repo.get_service(name)
    except NotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc
    return await repo.list_deployments(service=name, limit=limit)


@router.get("/deployments/{deployment_id}", response_model=Deployment)
async def get_deployment(deployment_id: str, repo: Repo) -> Deployment:
    try:
        return await repo.get_deployment(deployment_id)
    except NotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc


@router.post(
    "/deployments/{deployment_id}/cancel",
    response_model=Deployment,
    dependencies=[Depends(require_principal)],
)
async def cancel_deployment(deployment_id: str, repo: Repo) -> Deployment:
    try:
        dep = await repo.get_deployment(deployment_id)
    except NotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc
    if dep.status != DeploymentStatus.PENDING:
        raise HTTPException(
            status.HTTP_409_CONFLICT, f"only pending deployments can be cancelled ({dep.status})"
        )
    return await repo.update_deployment(deployment_id, status=DeploymentStatus.CANCELLED)
