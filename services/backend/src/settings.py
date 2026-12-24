from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class Settings(BaseSettings):
    """Параметры запуска приложения."""

    model_config = SettingsConfigDict(hide_input_in_errors=True)
    debug: bool = False
    registration_enabled: bool = True
    jwt_secret_key: SecretStr = Field(default=SecretStr(""), min_length=32, validate_default=True)
    jwt_algorithm: Literal["HS256"] = "HS256"
    access_token_expire_minutes: int = Field(default=15, gt=0, le=525600)
    refresh_token_expire_days: int = Field(default=7, gt=0, le=3650)
    cors_origins: list[str] = Field(default_factory=list)
    batch_timeout_seconds: int = Field(default=30, gt=0, le=300)

    @field_validator("cors_origins")
    @classmethod
    def check_origins(cls, origins: list[str]) -> list[str]:
        for origin in origins:
            url = urlsplit(origin)
            if (
                url.scheme not in {"http", "https"}
                or not url.hostname
                or url.username is not None
                or "*" in origin
                or origin != f"{url.scheme}://{url.netloc}"
                or any(c.isspace() for c in origin)
                or url.port == 0
            ):
                raise ValueError("Ожидается точный источник http(s)://host[:port]")
        return origins

    app_title: str = "PanLab"
    environment: str = "development"


class SentrySettings(BaseSettings):
    """Настройки отправки ошибок и трассировок в Sentry."""

    model_config = SettingsConfigDict(env_prefix="SENTRY_", env_ignore_empty=True, hide_input_in_errors=True)

    enabled: bool = False
    dsn: SecretStr = SecretStr("")
    environment: str | None = None
    traces_sample_rate: float = Field(default=0.0, ge=0, le=1)
    release: str | None = None


class DatabaseSettings(BaseSettings):
    """Параметры PostgreSQL нужны только при открытии сессии."""

    postgres_host: str = "db"
    postgres_port: int = 5432
    postgres_user: str = "app"
    postgres_password: SecretStr = SecretStr("")
    postgres_db: str = "panlab"

    @property
    def database_url(self) -> URL:
        if not self.postgres_password.get_secret_value():
            raise ValueError("Для подключения к БД задайте POSTGRES_PASSWORD")
        return URL.create(
            "postgresql+asyncpg",
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )
