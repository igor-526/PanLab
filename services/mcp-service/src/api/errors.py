from collections.abc import Awaitable, Callable
from functools import wraps

from mcp.server.mcpserver.exceptions import ToolError

from core.exceptions import ClientError


def tool_errors[**P, R](func: Callable[P, Awaitable[R]]) -> Callable[P, Awaitable[R]]:
    """Переводит доменные ошибки в ошибку инструмента с текстом, понятным модели."""

    @wraps(func)
    async def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        try:
            return await func(*args, **kwargs)
        except ClientError as error:
            raise ToolError(error.detail) from None

    return wrapper
