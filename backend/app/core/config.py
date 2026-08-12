from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    environment: str = "development"
    debug: bool = False

    database_url: str = "postgresql+asyncpg://homehelper:homehelper@localhost:5432/homehelper"

    # Firebase Admin SDK: prefer Application Default Credentials (unset this
    # in production and rely on GOOGLE_APPLICATION_CREDENTIALS / workload
    # identity instead of committing a key file).
    firebase_credentials_path: str | None = None
    firebase_project_id: str | None = None

    # Comma-separated list, e.g. "https://app.example.com,https://admin.example.com"
    cors_allowed_origins: str = ""

    invitation_ttl_hours: int = 72

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_allowed_origins.split(",") if origin.strip()]

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
