"""Runtime configuration loaded from environment variables (12-factor)."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All settings are read from ``CP_``-prefixed environment variables."""

    model_config = SettingsConfigDict(env_prefix="CP_", env_file=".env", extra="ignore")

    app_name: str = "platform-control-plane"
    environment: Literal["local", "dev", "staging", "prod"] = "local"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    docs_enabled: bool = Field(default=True, description="Expose /docs and /openapi.json")

    auth_enabled: bool = True
    api_token_hashes: dict[str, str] = Field(
        default_factory=dict,
        description="principal -> sha256 hex of its bearer token (JSON in CP_API_TOKEN_HASHES)",
    )

    deployer: Literal["dry-run", "github"] = "dry-run"
    github_api_url: str = "https://api.github.com"
    github_token: SecretStr | None = None
    gitops_repository: str = "siyaduttsharma/devops-platform"
    gitops_branch: str = "main"
    gitops_values_path: str = "deploy/helm/{service}/values-{environment}.yaml"


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance (override in tests via dependency_overrides)."""
    return Settings()
