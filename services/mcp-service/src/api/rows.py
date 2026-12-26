from uuid import UUID

from mcp.server.mcpserver import MCPServer
from mcp_types import ToolAnnotations

from core.schemas import CellInput, Created, Done
from depends.services import get_row_service

from .errors import tool_errors

WRITE = {"read_only_hint": False, "destructive_hint": False}

CELL_DESCRIPTION = """Set the value of ONE cell: a row (cosmetic) and a column, both by UUID from get_table_schema.
Pass null as value to clear the cell. Formula columns and columns with editable=false are rejected.

Value format by column type:
| column type | value | example |
| text | string | "Night cream" |
| integer | whole number (not a string, no fraction) | 50 |
| decimal | number | 12.5 |
| boolean | true or false | true |
| date | "YYYY-MM-DD" | "2027-02-15" |
| time | "HH:MM" | "09:30" |
| datetime | "YYYY-MM-DDTHH:MM:00Z" (UTC, seconds are 00) | "2026-12-24T10:00:00Z" |
| dictionary | list of option UUIDs from the column options, exactly one item when multiple=false | ["<option uuid>"] |
The product name is not a cell, change it with rename_cosmetic."""

DELETE_ROW_DESCRIPTION = (
    "DESTRUCTIVE. Permanently delete one cosmetic row with all its cell values. Call it only when the user "
    "explicitly asked to delete this item. If the request is implicit or ambiguous, ask the user for confirmation "
    "in the chat first."
)


def register_row_tools(server: MCPServer) -> None:
    @server.tool(
        name="create_cosmetic",
        description=(
            "Create one cosmetic with the given name (1-255 characters) and return its {uuid}. "
            "Use the uuid right away to fill cells with update_cosmetic_cell. One call creates one row."
        ),
        annotations=ToolAnnotations(title="Create cosmetic", **WRITE),
    )
    @tool_errors
    async def create_cosmetic(name: str, workspace_uuid: UUID | None = None) -> Created:
        return await get_row_service(workspace_uuid).create(name)

    @server.tool(
        name="rename_cosmetic",
        description="Change the name of one cosmetic by row UUID. Returns {ok: true}.",
        annotations=ToolAnnotations(title="Rename cosmetic", idempotent_hint=True, **WRITE),
    )
    @tool_errors
    async def rename_cosmetic(row: UUID, name: str, workspace_uuid: UUID | None = None) -> Done:
        return await get_row_service(workspace_uuid).rename(row, name)

    @server.tool(
        name="update_cosmetic_cell",
        description=CELL_DESCRIPTION,
        annotations=ToolAnnotations(title="Update cell", idempotent_hint=True, **WRITE),
    )
    @tool_errors
    async def update_cosmetic_cell(
        row: UUID, column: UUID, value: CellInput, workspace_uuid: UUID | None = None
    ) -> Done:
        return await get_row_service(workspace_uuid).write_cell(row, column, value)

    @server.tool(
        name="delete_cosmetic",
        description=DELETE_ROW_DESCRIPTION,
        annotations=ToolAnnotations(title="Delete cosmetic", read_only_hint=False, destructive_hint=True),
    )
    @tool_errors
    async def delete_cosmetic(row: UUID, workspace_uuid: UUID | None = None) -> Done:
        return await get_row_service(workspace_uuid).delete(row)
