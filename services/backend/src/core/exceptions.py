class ClientError(Exception):
    """Ошибка с безопасным сообщением, предназначенным для пользователя."""

    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


class UnauthorizedError(ClientError):
    """Отсутствие действительной авторизации или ошибка проверки пароля."""
