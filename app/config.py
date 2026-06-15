from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration, loaded from environment variables."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Flask
    secret_key: str = "dev-change-me-in-production"

    # External APIs
    openai_api_key: str = ""
    anthropic_api_key: str = ""

    # Model selection — Haiku 4.5 is the cheap default (~2 cents/meeting);
    # set ANTHROPIC_MODEL=claude-opus-4-8 or claude-sonnet-4-6 for higher quality.
    anthropic_model: str = "claude-haiku-4-5"
    whisper_model: str = "whisper-1"

    # Infrastructure
    database_url: str = "postgresql://postgres:postgres@localhost:5432/meetings"
    redis_url: str = "redis://localhost:6379/0"

    # When true, process meetings inline in the request instead of via Celery.
    # Handy for running without Redis/worker during local dev.
    sync_processing: bool = False

    # Uploads
    upload_dir: str = "/tmp/meeting_uploads"
    max_upload_mb: int = 200


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
