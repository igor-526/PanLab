from uuid import UUID

from mcp.server.mcpserver import MCPServer
from mcp_types import ToolAnnotations

from core.schemas import Created, Done, FilterPreset, FilterPresetList
from core.schemas.api import FilterPresetCreate, FilterSpec, SortRule, TotalRule
from depends.services import get_filter_preset_service

from .errors import tool_errors
from .guides import TABLE_WORKSPACE_HINT

WRITE = {"read_only_hint": False, "destructive_hint": False}


def register_filter_preset_tools(server: MCPServer) -> None:
    @server.tool(
        name="list_filter_presets",
        description="List saved table views as {presets: [{uuid, name}]}." + TABLE_WORKSPACE_HINT,
        annotations=ToolAnnotations(title="List filter presets", read_only_hint=True),
    )
    @tool_errors
    async def list_filter_presets(workspace_uuid: UUID | None = None) -> FilterPresetList:
        return await get_filter_preset_service(workspace_uuid).list()

    @server.tool(
        name="get_filter_preset",
        description=(
            "Read a saved view by preset_id from list_filter_presets."
            " Returns its name, uuid, filter, sort, column_uuids and totals." + TABLE_WORKSPACE_HINT
        ),
        annotations=ToolAnnotations(title="Get filter preset", read_only_hint=True),
    )
    @tool_errors
    async def get_filter_preset(preset_id: UUID, workspace_uuid: UUID | None = None) -> FilterPreset:
        return await get_filter_preset_service(workspace_uuid).get(preset_id)

    @server.tool(
        name="create_filter_preset",
        description=(
            "Save a table view and return {uuid}. The name must be unique in the workspace, ignoring case,"
            " and contain 1-63 characters after trimming. Use filter, sort and totals as in search_cosmetics."
            " Supply column_uuids in display order; omit it or pass [] for all columns."
            " To save just the product name column, use its nil UUID. Pagination is not saved." + TABLE_WORKSPACE_HINT
        ),
        annotations=ToolAnnotations(title="Create filter preset", **WRITE),
    )
    @tool_errors
    async def create_filter_preset(
        name: str,
        filter: FilterSpec | None = None,
        sort: list[SortRule] | None = None,
        column_uuids: list[UUID] | None = None,
        totals: list[TotalRule] | None = None,
        workspace_uuid: UUID | None = None,
    ) -> Created:
        preset = FilterPresetCreate(
            name=name, filter=filter or FilterSpec(), sort=sort or [], column_uuids=column_uuids, totals=totals or []
        )
        return await get_filter_preset_service(workspace_uuid).create(preset)

    @server.tool(
        name="rename_filter_preset",
        description=(
            "Rename a saved view by preset_id from list_filter_presets. Its saved settings stay the same."
            " The name must be unique in the workspace, ignoring case, and contain 1-63 characters after trimming."
            " Returns {ok: true}." + TABLE_WORKSPACE_HINT
        ),
        annotations=ToolAnnotations(title="Rename filter preset", idempotent_hint=True, **WRITE),
    )
    @tool_errors
    async def rename_filter_preset(preset_id: UUID, name: str, workspace_uuid: UUID | None = None) -> Done:
        return await get_filter_preset_service(workspace_uuid).rename(preset_id, name)

    @server.tool(
        name="delete_filter_preset",
        description=(
            "Permanently delete the saved view by preset_id from list_filter_presets on the user's explicit request."
            " Returns {ok: true}." + TABLE_WORKSPACE_HINT
        ),
        annotations=ToolAnnotations(title="Delete filter preset", read_only_hint=False, destructive_hint=True),
    )
    @tool_errors
    async def delete_filter_preset(preset_id: UUID, workspace_uuid: UUID | None = None) -> Done:
        return await get_filter_preset_service(workspace_uuid).delete(preset_id)
