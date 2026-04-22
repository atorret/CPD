from functools import lru_cache

from pydantic import Field, PostgresDsn
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    app_name: str = "CacaPajaDutxa API"
    database_url: str = Field(
        ...,
        description="SQLAlchemy URL, e.g. postgresql+psycopg2://user:pass@host:5432/postgres",
    )
    secret_key: str = Field(
        ..., min_length=32, description="HMAC key for JWT (min 32 chars in production)"
    )
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24 * 7
    dev_mode: bool = False
    cors_origins: str = "http://localhost,http://127.0.0.1"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


def reset_settings_cache() -> None:
    get_settings.cache_clear()
