from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class Settings(BaseSettings):
    """Параметры запуска приложения."""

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
            raise ValueError("Для сидирования задайте POSTGRES_PASSWORD")
        return URL.create(
            "postgresql+asyncpg",
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )
