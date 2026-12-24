from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Параметры запуска MCP-сервиса. БД и секретов приложения нет."""

    model_config = SettingsConfigDict(hide_input_in_errors=True)

    debug: bool = False
    environment: str = "development"
    backend_url: str = Field(default="http://backend-service:8000", description="Адрес backend без завершающего слэша")
    formulas_guide_path: str = Field(
        default="/app/docs/formulas.md", description="Файл руководства по формулам, копируется в образ при сборке"
    )


class SentrySettings(BaseSettings):
    """Настройки отправки ошибок и трассировок в Sentry."""

    model_config = SettingsConfigDict(env_prefix="SENTRY_", env_ignore_empty=True, hide_input_in_errors=True)

    enabled: bool = False
    dsn: SecretStr = SecretStr("")
    environment: str | None = None
    traces_sample_rate: float = Field(default=0.0, ge=0, le=1)
    release: str | None = None
