class ClientError(Exception):
    """Ошибка с безопасным сообщением, которое увидит пользователь MCP-клиента."""

    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


class UnauthorizedError(ClientError):
    """Токен интеграции отсутствует, недействителен или перевыпущен."""
