from collections.abc import Awaitable, Callable
from functools import wraps

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp_types import ToolAnnotations

from core.exceptions import ClientError
from core.schemas import Whoami
from depends.services import get_whoami


def tool_errors[**P, R](func: Callable[P, Awaitable[R]]) -> Callable[P, Awaitable[R]]:
    """Переводит доменные ошибки в ошибку инструмента с текстом, понятным модели."""

    @wraps(func)
    async def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        try:
            return await func(*args, **kwargs)
        except ClientError as error:
            raise ToolError(error.detail) from None

    return wrapper


def register_tools(server: MCPServer) -> None:
    @server.tool(
        name="whoami",
        description="Return the PanLab account that owns the integration token: id, email, name and workspace id.",
        annotations=ToolAnnotations(title="Who am I", read_only_hint=True),
    )
    @tool_errors
    async def whoami() -> Whoami:
        return await get_whoami().whoami()
