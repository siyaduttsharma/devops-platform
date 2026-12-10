"""Domain and API models."""

from datetime import UTC, datetime
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

Slug = Annotated[
    str,
    Field(min_length=2, max_length=63, pattern=r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?$"),
]


def utcnow() -> datetime:
    return datetime.now(UTC)


class Tier(StrEnum):
    """Business criticality; drives SLO targets, paging and change policy."""

    CRITICAL = "critical"
    HIGH = "high"
    STANDARD = "standard"


class Environment(StrEnum):
    DEV = "dev"
    STAGING = "staging"
    PROD = "prod"


class ServiceBase(BaseModel):
    team: Slug = Field(description="Owning team slug, e.g. payments")
    description: str = Field(default="", max_length=500)
    tier: Tier = Tier.STANDARD
    repository: HttpUrl
    slo_availability: float = Field(default=99.9, ge=90.0, le=99.999)
    oncall_rotation: str | None = Field(default=None, max_length=100)
    environments: list[Environment] = Field(
        default_factory=lambda: [Environment.DEV, Environment.STAGING, Environment.PROD]
    )


class ServiceCreate(ServiceBase):
    name: Slug = Field(description="DNS-safe service name, unique across the catalog")


class ServiceUpdate(BaseModel):
    """Partial update; omitted fields are left unchanged."""

    model_config = ConfigDict(extra="forbid")

    team: Slug | None = None
    description: str | None = Field(default=None, max_length=500)
    tier: Tier | None = None
    repository: HttpUrl | None = None
    slo_availability: float | None = Field(default=None, ge=90.0, le=99.999)
    oncall_rotation: str | None = Field(default=None, max_length=100)
    environments: list[Environment] | None = None


class Service(ServiceCreate):
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class Page[T](BaseModel):
    items: list[T]
    total: int
    limit: int
    offset: int
