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


class DeploymentStrategy(StrEnum):
    CANARY = "canary"
    ROLLING = "rolling"


class DeploymentStatus(StrEnum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"

    @property
    def is_terminal(self) -> bool:
        return self in {self.SUCCEEDED, self.FAILED, self.CANCELLED}


class DeploymentRequest(BaseModel):
    environment: Environment
    image_tag: str = Field(
        pattern=r"^[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}$",
        description="OCI image tag to roll out, e.g. a git SHA or semver",
        examples=["1.4.2", "sha-3f9c2a1"],
    )
    strategy: DeploymentStrategy = DeploymentStrategy.CANARY
    reason: str = Field(default="", max_length=280, description="Change description for audit")


class Deployment(DeploymentRequest):
    id: str
    service: str
    status: DeploymentStatus = DeploymentStatus.PENDING
    requested_by: str
    message: str | None = None
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)
