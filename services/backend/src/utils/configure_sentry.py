import re
from typing import Any

import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration

from settings import SentrySettings

TOKEN_PATTERN = re.compile(r"pl_[A-Za-z0-9_-]{20,}")
SECRET_HEADERS = {"x-integration-token", "authorization", "cookie"}


def scrub_event(event: Any, hint: Any) -> Any:
    """Удаляет токен интеграции и секретные заголовки из события до отправки."""
    request = event.get("request") or {}
    headers = request.get("headers")
    if isinstance(headers, dict):
        request["headers"] = {k: v for k, v in headers.items() if k.lower() not in SECRET_HEADERS}
    return _mask(event)


def _mask(value: Any) -> Any:
    if isinstance(value, str):
        return TOKEN_PATTERN.sub("[token]", value)
    if isinstance(value, dict):
        return {k: _mask(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_mask(v) for v in value]
    return value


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
        before_send=scrub_event,
    )
