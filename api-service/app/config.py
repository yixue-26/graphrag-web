"""Application configuration read from environment variables."""

import os
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for the API service."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Directory that contains listing.json + one subfolder per dataset.
    data_root: str = os.getenv("DATA_ROOT", "/yx/graphrag/projects")

    # Comma-separated CORS origins.
    cors_origins: str = "http://localhost:5173,http://localhost:4173,http://10.10.61.188:8501"

    # Fallback API key for graphrag settings.yaml substitution.
    graphrag_api_key: str = os.getenv("GRAPHRAG_API_KEY", "ollama")

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
