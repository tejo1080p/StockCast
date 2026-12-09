"""All configuration comes from environment variables (or a local .env file)."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "StockCast"
    app_env: str = "local"
    github_url: str = "https://github.com/tejo1080p/StockCast"
    guide_url: str = "https://github.com/tejo1080p/StockCast/blob/main/GUIDE.md"

    database_url: str = "sqlite:///./local.db"
    db_hostaddr: str | None = None  # local-only DNS workaround (libpq hostaddr)

    storage_secret: str = "change-me-in-production"
    cors_origins: list[str] = []

    # Planning defaults (all can be changed in the UI)
    default_service_level: float = 0.95
    default_lead_time_weeks: int = 2
    default_review_weeks: int = 1


@lru_cache
def get_settings() -> Settings:
    return Settings()
