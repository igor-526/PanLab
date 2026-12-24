from contextvars import ContextVar

# Токен живёт только в контексте одного запроса и нигде не сохраняется.
request_token: ContextVar[str | None] = ContextVar("request_token", default=None)
