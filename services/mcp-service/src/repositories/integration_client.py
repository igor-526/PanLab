import logging
from collections.abc import Mapping
from uuid import UUID

import httpx2
from pydantic import BaseModel, ValidationError

from core.exceptions import ClientError, UnauthorizedError

logger = logging.getLogger(__name__)

INVALID_TOKEN = "Токен интеграции недействителен или был перевыпущен"


class IntegrationClient:
    """Транспорт к интеграционному API backend. Токен передаётся на каждый запрос и не сохраняется."""

    def __init__(self, client: httpx2.AsyncClient, workspace_uuid: UUID | None = None) -> None:
        self._client = client
        self._workspace_uuid = workspace_uuid

    async def _send(
        self,
        method: str,
        path: str,
        token: str,
        body: str | None = None,
        *,
        params: Mapping[str, str | list[str]] | None = None,
    ) -> httpx2.Response:
        try:
            headers = {"X-Integration-Token": token}
            if body is not None:
                headers["Content-Type"] = "application/json"
            if self._workspace_uuid is not None:
                params = {**(params or {}), "workspace_uuid": str(self._workspace_uuid)}
            response = await self._client.request(method, path, headers=headers, content=body, params=params)
        except httpx2.HTTPError as exc:
            # Текст исключения httpx может содержать заголовки, поэтому пишем только тип.
            logger.error("Сбой обращения к backend: %s", type(exc).__name__)
            raise ClientError("Backend временно недоступен. Повторите вызов позже") from None
        if response.status_code == 401:
            raise UnauthorizedError(INVALID_TOKEN)
        if response.status_code in {400, 404}:
            raise ClientError(self._detail(response))
        if response.status_code not in {200, 204}:
            logger.error("Неожиданный ответ backend: %s", self._where(response))
            raise ClientError(f"Backend вернул неожиданный ответ ({self._where(response)})")
        return response

    @staticmethod
    def _where(response: httpx2.Response) -> str:
        """Статус и маршрут без заголовков, query и тела, чтобы не раскрыть токен и данные."""
        request = response.request
        return f"HTTP {response.status_code}, {request.method} {request.url.path}"

    def _parse[M: BaseModel](self, response: httpx2.Response, model: type[M], *, wrap: str | None = None) -> M:
        try:
            payload = response.json()
            return model.model_validate({wrap: payload} if wrap is not None else payload)
        except ValueError, ValidationError:
            # Текст ValidationError содержит значения из ответа, поэтому пишем только имя модели и маршрут.
            logger.error("Ответ backend нарушает схему %s: %s", model.__name__, self._where(response))
            raise ClientError(
                f"Backend вернул ответ неожиданного формата ({self._where(response)}, схема {model.__name__})"
            ) from None

    @staticmethod
    def _detail(response: httpx2.Response) -> str:
        try:
            detail = response.json()["detail"]
        except ValueError, KeyError, TypeError:
            return "Backend отклонил запрос"
        return detail if isinstance(detail, str) else "Backend отклонил запрос"
