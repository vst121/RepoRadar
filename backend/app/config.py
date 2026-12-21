from functools import lru_cache

from pydantic import Field, HttpUrl, PositiveFloat, PositiveInt
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    github_api_url: HttpUrl = HttpUrl("https://api.github.com/")
    github_token: str | None = None
    github_timeout_seconds: PositiveFloat = 10.0
    github_max_pages: PositiveInt = 10
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])


@lru_cache
def get_settings() -> Settings:
    return Settings()
