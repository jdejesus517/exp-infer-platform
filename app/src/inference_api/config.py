"""Service settings, read from environment variables."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Service settings, read from `APP_`-prefixed environment variables."""

    model_config = SettingsConfigDict(env_prefix="APP_")

    name: str = Field(
        default="LLM Inference API",
        description="API title shown in the OpenAPI docs. Set with `APP_NAME`.",
    )
    version: str = Field(
        default="0.1.0",
        description="API version shown in the OpenAPI docs. Set with `APP_VERSION`.",
    )


settings = Settings()
"""Settings loaded once at import time and shared by the app."""
