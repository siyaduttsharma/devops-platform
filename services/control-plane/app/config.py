"""Runtime configuration loaded from environment variables (12-factor)."""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All settings are read from ``CP_``-prefixed environment variables."""

    model_config = SettingsConfigDict(env_prefix="CP_", env_file=".env", extra="ignore")

    app_name: str = "platform-control-plane"
    environment: Literal["local", "dev", "staging", "prod"] = "local"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    docs_enabled: bool = Field(default=True, description="Expose /docs and /openapi.json")


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance (override in tests via dependency_overrides)."""
    return Settings()
