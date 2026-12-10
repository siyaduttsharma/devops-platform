"""Persistence layer.

`Repository` is the port the API depends on. The in-memory adapter backs
local development and tests; the production adapter targets PostgreSQL
(RDS) and implements the same protocol.
"""

import asyncio
from typing import Protocol

from app.models import Service, ServiceCreate, ServiceUpdate, utcnow


class NotFoundError(LookupError):
    pass


class ConflictError(ValueError):
    pass


class Repository(Protocol):
    async def ping(self) -> None: ...

    async def list_services(
        self, *, team: str | None, limit: int, offset: int
    ) -> tuple[list[Service], int]: ...

    async def get_service(self, name: str) -> Service: ...

    async def create_service(self, data: ServiceCreate) -> Service: ...

    async def update_service(self, name: str, data: ServiceUpdate) -> Service: ...

    async def delete_service(self, name: str) -> None: ...


class InMemoryRepository:
    def __init__(self) -> None:
        self._services: dict[str, Service] = {}
        self._lock = asyncio.Lock()

    async def ping(self) -> None:
        return None

    async def list_services(
        self, *, team: str | None, limit: int, offset: int
    ) -> tuple[list[Service], int]:
        items = sorted(self._services.values(), key=lambda s: s.name)
        if team:
            items = [s for s in items if s.team == team]
        return items[offset : offset + limit], len(items)

    async def get_service(self, name: str) -> Service:
        try:
            return self._services[name]
        except KeyError:
            raise NotFoundError(f"service '{name}' not found") from None

    async def create_service(self, data: ServiceCreate) -> Service:
        async with self._lock:
            if data.name in self._services:
                raise ConflictError(f"service '{data.name}' already exists")
            svc = Service(**data.model_dump())
            self._services[svc.name] = svc
            return svc

    async def update_service(self, name: str, data: ServiceUpdate) -> Service:
        async with self._lock:
            current = await self.get_service(name)
            changes = data.model_dump(exclude_unset=True)
            updated = current.model_copy(update={**changes, "updated_at": utcnow()})
            self._services[name] = updated
            return updated

    async def delete_service(self, name: str) -> None:
        async with self._lock:
            await self.get_service(name)
            del self._services[name]
