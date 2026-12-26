from uuid import UUID

from mcp.server.mcpserver import MCPServer
from mcp_types import ToolAnnotations

from core.schemas import Done
from core.schemas.projections.workspace import Workspace, WorkspaceList
from depends.services import get_workspace_service

from .errors import tool_errors
from .guides import WORKSPACE_DELETE_RULE
from .rows import WRITE


def register_workspace_tools(server: MCPServer) -> None:
    @server.tool(
        name="list_workspaces",
        description=(
            "List all workspaces owned by the account as {workspaces: [{uuid, name, is_primary}]}. "
            "If a name matches multiple workspaces, ask the user which one they mean."
        ),
        annotations=ToolAnnotations(title="List workspaces", read_only_hint=True),
    )
    @tool_errors
    async def list_workspaces() -> WorkspaceList:
        return await get_workspace_service().list()

    @server.tool(
        name="create_workspace",
        description="Create an empty workspace and return {uuid, name, is_primary}. The name is 1-100 characters.",
        annotations=ToolAnnotations(title="Create workspace", **WRITE),
    )
    @tool_errors
    async def create_workspace(name: str) -> Workspace:
        return await get_workspace_service().create(name)

    @server.tool(
        name="update_workspace",
        description="Rename the workspace with the explicit UUID and return {uuid, name, is_primary}.",
        annotations=ToolAnnotations(title="Rename workspace", idempotent_hint=True, **WRITE),
    )
    @tool_errors
    async def update_workspace(workspace_uuid: UUID, name: str) -> Workspace:
        return await get_workspace_service().update(workspace_uuid, name)

    @server.tool(
        name="set_primary_workspace",
        description=(
            "Make the workspace with the explicit UUID the account's primary workspace. "
            "Subsequent table calls without workspace_uuid use it immediately. Returns {ok: true}."
        ),
        annotations=ToolAnnotations(title="Set primary workspace", idempotent_hint=True, **WRITE),
    )
    @tool_errors
    async def set_primary_workspace(workspace_uuid: UUID) -> Done:
        return await get_workspace_service().set_primary(workspace_uuid)

    @server.tool(
        name="delete_workspace",
        description=(
            "DESTRUCTIVE. Permanently delete the workspace with the explicit UUID and all its table data. "
            "The account's last workspace cannot be deleted. Returns {ok: true}. " + WORKSPACE_DELETE_RULE
        ),
        annotations=ToolAnnotations(title="Delete workspace", read_only_hint=False, destructive_hint=True),
    )
    @tool_errors
    async def delete_workspace(workspace_uuid: UUID, replacement_uuid: UUID | None = None) -> Done:
        return await get_workspace_service().delete(workspace_uuid, replacement_uuid)
