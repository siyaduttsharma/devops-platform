"""Service catalog endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.dependencies import get_repository
from app.models import Page, Service, ServiceCreate, ServiceUpdate
from app.security import require_principal
from app.store import ConflictError, NotFoundError, Repository

router = APIRouter(prefix="/api/v1/services", tags=["catalog"])

Repo = Annotated[Repository, Depends(get_repository)]


@router.get("", response_model=Page[Service])
async def list_services(
    repo: Repo,
    team: Annotated[str | None, Query(description="Filter by owning team")] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Page[Service]:
    items, total = await repo.list_services(team=team, limit=limit, offset=offset)
    return Page[Service](items=items, total=total, limit=limit, offset=offset)


@router.post(
    "",
    response_model=Service,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_principal)],
)
async def register_service(body: ServiceCreate, repo: Repo) -> Service:
    try:
        return await repo.create_service(body)
    except ConflictError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc


@router.get("/{name}", response_model=Service)
async def get_service(name: str, repo: Repo) -> Service:
    try:
        return await repo.get_service(name)
    except NotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc


@router.patch("/{name}", response_model=Service, dependencies=[Depends(require_principal)])
async def update_service(name: str, body: ServiceUpdate, repo: Repo) -> Service:
    try:
        return await repo.update_service(name, body)
    except NotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc


@router.delete(
    "/{name}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_principal)]
)
async def deregister_service(name: str, repo: Repo) -> None:
    try:
        await repo.delete_service(name)
    except NotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc
