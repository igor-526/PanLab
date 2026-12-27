from typing import Any
from uuid import UUID

from mcp.server.mcpserver import MCPServer
from mcp_types import ToolAnnotations

from core.schemas import BatchResult, CosmeticRows
from depends.services import get_batch_service

from .errors import tool_errors
from .guides import COLUMN_SELECTION_HINT, GUIDES_HINT

BATCH_RULES = (
    "All operations run in ONE transaction in the given order: the first error rolls everything back and the error "
    "text starts with 'Operation #<index> (<op>)'. Fix that operation and resend the WHOLE batch. "
    "Limits: 50 operations, 250 new rows, 3000 cells, 50 columns per operation, 500 dictionary options, 30 seconds. "
    'References: give a created column or row an alias with "as", then use "@alias" instead of a UUID later in '
    'the same batch (cells keys, row, column fields); a dictionary value "@alias.Label" means the option with that '
    "label of the column created under the alias. dry_run=true executes and rolls back, the result shows what would "
    "happen. There is no deduplication: resending a batch creates new rows again, so after a lost answer check the "
    f"table with search_cosmetics first. {GUIDES_HINT} Read get_guide('batch') before the first batch."
)

SAFE_DESCRIPTION = (
    "Apply a list of NON-destructive operations to the table atomically: schema, dictionaries and rows in a few calls "
    "instead of one call per item. Each operation is an object with 'op':\n"
    "- create_columns {columns:[{title,type,as?,editable?,multiple?,options?:[{label}],expression?,fill?,hint?}]} "
    '(expression makes a formula column and may read earlier columns of the same batch as col_id("@alias"))\n'
    "- update_columns {columns:[{column,title?,editable?,multiple?,fill?,hint?}]}\n"
    "- pin_columns {columns:[{column,pinned}]}; reorder_columns {columns:[all extra column refs in order]}\n"
    "- set_options {columns:[{column,options:[{uuid?,label}]}]} (full list, omitted options are deleted)\n"
    "- update_formulas {formulas:[{column,expression,revision?}]}\n"
    "- create_rows {rows:[{name,as?,cells:{<column ref>: value}}]}\n"
    "- rename_rows {rows:[{row,name}]}; set_cells {cells:[{row,column,value}]}\n"
    "- set_cells_where {filter,column,value,expected_affected} (filter as in search_cosmetics; run dry_run first, "
    "then pass the preview 'affected' as expected_affected)\n"
    "Cell values follow update_cosmetic_cell. Result: one entry per operation with created UUIDs in request order, "
    "dictionary options with UUIDs, affected and samples. " + BATCH_RULES
)

DESTRUCTIVE_DESCRIPTION = (
    "DESTRUCTIVE and irreversible. Atomically delete or clear data. Call it only when the user explicitly asked for "
    "this deletion; if the request is ambiguous ask in the chat first. ALWAYS call first with dry_run=true and show "
    "the user the affected count and samples, then repeat with the same operations and expected_affected equal to "
    "the preview. Operations ('op'):\n"
    "- delete_rows {rows:[row refs], expected_affected}\n"
    "- delete_rows_where {filter, expected_affected}\n"
    "- clear_cells_where {filter, column, expected_affected}\n"
    "- delete_columns {columns:[column refs]} (a column used by a formula is rejected)\n" + BATCH_RULES
)


def register_batch_tools(server: MCPServer) -> None:
    @server.tool(
        name="apply_batch",
        description=SAFE_DESCRIPTION,
        annotations=ToolAnnotations(title="Apply batch", read_only_hint=False, destructive_hint=False),
    )
    @tool_errors
    async def apply_batch(
        operations: list[dict[str, Any]], dry_run: bool = False, workspace_uuid: UUID | None = None
    ) -> BatchResult:
        return await get_batch_service(workspace_uuid).apply(operations, dry_run, destructive=False)

    @server.tool(
        name="apply_destructive_batch",
        description=DESTRUCTIVE_DESCRIPTION,
        annotations=ToolAnnotations(title="Apply destructive batch", read_only_hint=False, destructive_hint=True),
    )
    @tool_errors
    async def apply_destructive_batch(
        operations: list[dict[str, Any]], dry_run: bool = False, workspace_uuid: UUID | None = None
    ) -> BatchResult:
        return await get_batch_service(workspace_uuid).apply(operations, dry_run, destructive=True)

    @server.tool(
        name="get_cosmetics",
        description=(
            "Return up to 100 cosmetic rows by UUID in the request order, in the same format as get_cosmetic. "
            "Use it to verify a batch result instead of calling get_cosmetic repeatedly. " + COLUMN_SELECTION_HINT
        ),
        annotations=ToolAnnotations(title="Get cosmetics", read_only_hint=True),
    )
    @tool_errors
    async def get_cosmetics(
        rows: list[UUID], workspace_uuid: UUID | None = None, column_uuids: list[UUID] | None = None
    ) -> CosmeticRows:
        return await get_batch_service(workspace_uuid).rows(rows, column_uuids)
