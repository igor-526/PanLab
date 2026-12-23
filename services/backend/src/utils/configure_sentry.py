import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration

from settings import SentrySettings


def configure_sentry(settings: SentrySettings, environment: str) -> None:
    """Подключает мониторинг до регистрации обработчиков FastAPI."""
    if not settings.enabled:
        return
    dsn = settings.dsn.get_secret_value().strip()
    if not dsn:
        raise ValueError("При включённом Sentry требуется SENTRY_DSN")

    sentry_sdk.init(
        dsn=dsn,
        environment=settings.environment or environment,
        release=settings.release,
        traces_sample_rate=settings.traces_sample_rate,
        integrations=[FastApiIntegration(), SqlalchemyIntegration()],
        data_collection={
            "stack_frame_variables": False,
            "http_headers": {"request": {"mode": "off"}},
            "http_bodies": [],
            "cookies": {"mode": "off"},
            "database_query_data": False,
            "url_query_params": {"mode": "off"},
        },
        max_request_body_size="never",
    )
