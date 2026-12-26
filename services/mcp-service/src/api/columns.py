from uuid import UUID

from mcp.server.mcpserver import MCPServer
from mcp_types import ToolAnnotations

from core.entities import ColumnType
from core.schemas import ColumnChanges, Created, Done, OptionInput, OptionList
from depends.services import get_column_service

from .errors import tool_errors
from .rows import WRITE

CREATE_DESCRIPTION = """Create one plain (non-formula) column and return its {uuid}. The type cannot be changed later.
type is one of text, integer, decimal, date, time, datetime, boolean, dictionary.
For a dictionary column pass multiple (true allows several options per cell) and options as a list of
{label} objects (new options have no uuid). The option UUIDs are returned by get_table_schema afterwards.
editable=false makes the column read-only. fill is a color like "#aabbcc", hint is the header tooltip.
For a computed column use create_formula_column instead."""

UPDATE_DESCRIPTION = """Change settings of one existing column by UUID. Only the fields you pass are changed:
title, editable, multiple (dictionary only), fill ("#RRGGBB", null removes the fill), hint (header tooltip).
The type cannot change. To edit dictionary options use set_dictionary_options, to edit a formula use update_formula.
Returns {ok: true}."""

DELETE_COLUMN_DESCRIPTION = (
    "DESTRUCTIVE. Permanently delete one column with all its values. A column used as a source by a formula is "
    "refused with the name of the dependent formula. Call it only when the user explicitly asked to delete this "
    "column. If the request is implicit or ambiguous, ask the user for confirmation in the chat first."
)

OPTIONS_DESCRIPTION = """Replace the full option list of a dictionary column. Pass every option you want to keep in the
new order: existing options as {uuid, label} (a changed label renames the option), new options as {label} without uuid.
Options that are missing from the list are deleted and cells that used them are cleared.
Returns the resulting options with UUIDs, including the new ones."""


def register_column_tools(server: MCPServer) -> None:
    @server.tool(
        name="create_column",
        description=CREATE_DESCRIPTION,
        annotations=ToolAnnotations(title="Create column", **WRITE),
    )
    @tool_errors
    async def create_column(
        title: str,
        type: ColumnType,
        editable: bool = True,
        multiple: bool | None = None,
        options: list[OptionInput] | None = None,
        workspace_uuid: UUID | None = None,
    ) -> Created:
        return await get_column_service(workspace_uuid).create(title, type, editable, multiple, options)

    @server.tool(
        name="update_column",
        description=UPDATE_DESCRIPTION,
        annotations=ToolAnnotations(title="Update column", idempotent_hint=True, **WRITE),
    )
    @tool_errors
    async def update_column(column: UUID, changes: ColumnChanges, workspace_uuid: UUID | None = None) -> Done:
        return await get_column_service(workspace_uuid).update(column, changes)

    @server.tool(
        name="delete_column",
        description=DELETE_COLUMN_DESCRIPTION,
        annotations=ToolAnnotations(title="Delete column", read_only_hint=False, destructive_hint=True),
    )
    @tool_errors
    async def delete_column(column: UUID, workspace_uuid: UUID | None = None) -> Done:
        return await get_column_service(workspace_uuid).delete(column)

    @server.tool(
        name="reorder_columns",
        description=(
            "Set the order of the extra columns. uuids must list EVERY column from get_table_schema except the "
            "product name column, each exactly once, in the new order. Returns {ok: true}."
        ),
        annotations=ToolAnnotations(title="Reorder columns", idempotent_hint=True, **WRITE),
    )
    @tool_errors
    async def reorder_columns(uuids: list[UUID], workspace_uuid: UUID | None = None) -> Done:
        return await get_column_service(workspace_uuid).reorder(uuids)

    @server.tool(
        name="pin_column",
        description="Pin (pinned=true) or unpin one column so it stays visible while scrolling. Returns {ok: true}.",
        annotations=ToolAnnotations(title="Pin column", idempotent_hint=True, **WRITE),
    )
    @tool_errors
    async def pin_column(column: UUID, pinned: bool, workspace_uuid: UUID | None = None) -> Done:
        return await get_column_service(workspace_uuid).pin(column, pinned)

    @server.tool(
        name="set_dictionary_options",
        description=OPTIONS_DESCRIPTION,
        annotations=ToolAnnotations(title="Set dictionary options", idempotent_hint=True, **WRITE),
    )
    @tool_errors
    async def set_dictionary_options(
        column: UUID, options: list[OptionInput], workspace_uuid: UUID | None = None
    ) -> OptionList:
        return await get_column_service(workspace_uuid).set_options(column, options)
