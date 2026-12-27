from mcp.server.mcpserver import MCPServer
from mcp_types import ToolAnnotations

from core.schemas import Whoami
from depends.services import get_whoami

from .batch import register_batch_tools
from .columns import register_column_tools
from .errors import tool_errors
from .filter_presets import register_filter_preset_tools
from .formulas import register_formula_tools
from .guides import register_guide_tools
from .prompts import register_prompts
from .rows import register_row_tools
from .tables import register_table_tools
from .workspaces import register_workspace_tools


def register_tools(server: MCPServer) -> None:
    @server.tool(
        name="whoami",
        description="Return the PanLab account that owns the integration token, including its primary workspace UUID.",
        annotations=ToolAnnotations(title="Who am I", read_only_hint=True),
    )
    @tool_errors
    async def whoami() -> Whoami:
        return await get_whoami().whoami()

    register_guide_tools(server)
    register_workspace_tools(server)
    register_table_tools(server)
    register_filter_preset_tools(server)
    register_row_tools(server)
    register_column_tools(server)
    register_formula_tools(server)
    register_batch_tools(server)
    register_prompts(server)
