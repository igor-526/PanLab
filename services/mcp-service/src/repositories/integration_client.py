import logging

import httpx2

from core.exceptions import ClientError, UnauthorizedError

logger = logging.getLogger(__name__)

INVALID_TOKEN = "Токен интеграции недействителен или был перевыпущен"


class IntegrationClient:
    """Транспорт к интеграционному API backend. Токен передаётся на каждый запрос и не сохраняется."""

    def __init__(self, client: httpx2.AsyncClient) -> None:
        self._client = client

    async def _send(self, method: str, path: str, token: str, body: str | None = None) -> httpx2.Response:
        try:
            headers = {"X-Integration-Token": token}
            if body is None:
                response = await self._client.request(method, path, headers=headers)
            else:
                headers["Content-Type"] = "application/json"
                response = await self._client.request(method, path, headers=headers, content=body)
        except httpx2.HTTPError as exc:
            # Текст исключения httpx может содержать заголовки, поэтому пишем только тип.
            logger.error("Сбой обращения к backend: %s", type(exc).__name__)
            raise ClientError("Backend временно недоступен. Повторите вызов позже") from None
        if response.status_code == 401:
            raise UnauthorizedError(INVALID_TOKEN)
        if response.status_code == 400:
            raise ClientError(self._detail(response))
        if response.status_code not in {200, 204}:
            logger.error("Неожиданный ответ backend: %s", response.status_code)
            raise ClientError("Backend вернул неожиданный ответ")
        return response

    @staticmethod
    def _detail(response: httpx2.Response) -> str:
        try:
            detail = response.json()["detail"]
        except ValueError, KeyError, TypeError:
            return "Backend отклонил запрос"
        return detail if isinstance(detail, str) else "Backend отклонил запрос"
