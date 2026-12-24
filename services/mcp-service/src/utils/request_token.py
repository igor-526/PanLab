from core.exceptions import UnauthorizedError
from utils.token_context import request_token


class RequestToken:
    """Токен текущего запроса из контекста, заполненного ASGI-middleware."""

    def current(self) -> str:
        token = request_token.get()
        if not token:
            raise UnauthorizedError("Токен интеграции не передан")
        return token
