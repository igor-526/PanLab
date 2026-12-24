from mcp.server.mcpserver import MCPServer
from mcp_types import ToolAnnotations

from core.schemas import Whoami
from depends.services import get_whoami

from .errors import tool_errors
from .tables import register_table_tools


def register_tools(server: MCPServer) -> None:
    @server.tool(
        name="whoami",
        description="Return the PanLab account that owns the integration token: id, email, name and workspace id.",
        annotations=ToolAnnotations(title="Who am I", read_only_hint=True),
    )
    @tool_errors
    async def whoami() -> Whoami:
        return await get_whoami().whoami()

    register_table_tools(server)
