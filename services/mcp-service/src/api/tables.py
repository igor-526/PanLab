import json
from uuid import UUID

from mcp.server.mcpserver import MCPServer
from mcp_types import ToolAnnotations

from core.schemas import CosmeticPage, CosmeticRow, FilterSpec, SortRule, TableSchema, TotalRule
from depends.services import get_cosmetic_read

from .errors import tool_errors
from .guides import COLUMN_SELECTION_HINT, GUIDES_HINT, TABLE_WORKSPACE_HINT, UUID_RULE

NULL_UUID = "00000000-0000-0000-0000-000000000000"
READ_ONLY = {"read_only_hint": True}

SCHEMA_DESCRIPTION = (
    "Return the structure of the cosmetics table: every column with uuid, title, type, editable, pinned, multiple, "
    "dictionary options ({uuid, label}) and formula. A formula column has formula={expression, revision}; its type is "
    "the result type and it can be a source of other formulas. Call this tool FIRST for the chosen table: "
    "other tools address columns and rows by UUID only. "
    f"The product name column has the nil UUID {NULL_UUID}. {UUID_RULE} {GUIDES_HINT}"
)


def condition(logic: str | None, column: str, operator: str, value: object) -> dict[str, object]:
    return {"logic": logic, "column": column, "operator": operator, "value": value}


EXAMPLE_NAME = json.dumps(
    {
        "filter": {"groups": [{"logic": None, "conditions": [condition(None, NULL_UUID, "contains", "cream")]}]},
        "sort": [{"column": NULL_UUID, "direction": "asc"}],
    }
)
EXAMPLE_GROUPS = json.dumps(
    {
        "filter": {
            "groups": [
                {
                    "logic": None,
                    "conditions": [
                        condition(None, "<volume uuid>", "gt", 50),
                        condition("and", "<dictionary uuid>", "in", ["<option uuid>"]),
                    ],
                },
                {"logic": "or", "conditions": [condition(None, NULL_UUID, "equals", "Soap")]},
            ]
        }
    }
)

EXAMPLE_TOTALS = json.dumps(
    {
        "filter": {"groups": [{"logic": None, "conditions": [condition(None, NULL_UUID, "contains", "cream")]}]},
        "totals": [{"column": "<price uuid>", "function": "sum"}],
        "limit": 1,
    }
)

SEARCH_DESCRIPTION = f"""Search cosmetics with filters and sorting.
Columns are referenced by UUID from get_table_schema (the product name column is {NULL_UUID}).
{COLUMN_SELECTION_HINT} Filters, sorting, formulas and totals can use any column in the schema.

filter.groups is a list of groups (max 10), each with up to 20 conditions.
The first group and the first condition in a group have logic null,
all others need logic "and" or "or" (and binds tighter than or). A condition is {{column, operator, value}}.
sort is a list of up to 5 rules {{column, direction}} with direction "asc" or "desc".
Empty values always go last.
limit is 1-100 (default 50), offset is 0 or more. If next_offset is not null, call again with offset=next_offset.
To apply a saved view, pass preset_id from list_filter_presets for the same workspace.
The preset supplies filter, sort, totals and column_uuids; only limit and offset apply from the call.

Allowed operators by column type:
| column type | operators | value |
| text | equals, contains, regex | string |
| integer, decimal | equals, gt, gte, lt, lte | number |
| date | equals, gt, gte, lt, lte | "YYYY-MM-DD" |
| time | equals, gt, gte, lt, lte | "HH:MM" |
| datetime | equals, gt, gte, lt, lte | "YYYY-MM-DDTHH:MM:00Z" (UTC) |
| boolean | is | true or false |
| dictionary | in, not_in | list of option UUIDs |
Formula columns are filtered and sorted by their computed value according to their result type.
A formula column that uses an aggregate (sum, avg, count...) cannot be filtered, and one with join cannot be sorted.

totals (optional, max 10) returns aggregates over ALL rows that match the filter, not only the page: a list of
{{column, function}} with function sum, avg, min, max, count, count_distinct, count_true, count_empty or count_false.
count_empty counts missing values; count_false counts false values in a boolean column.
For a direct query, totals require at least one filter condition. The answer has totals: [{{column, function,
value, issue}}]; an empty set gives 0 for sum and all count functions, and null with an issue otherwise.
Example 3, sum of a decimal column for names containing "cream": {EXAMPLE_TOTALS}

Example 1, names containing "cream" sorted by name:
{EXAMPLE_NAME}
Example 2, volume over 50 and dictionary option chosen, or name equal to "Soap":
{EXAMPLE_GROUPS}"""


def register_table_tools(server: MCPServer) -> None:
    @server.tool(
        name="get_table_schema",
        description=SCHEMA_DESCRIPTION + TABLE_WORKSPACE_HINT,
        annotations=ToolAnnotations(title="Get table schema", **READ_ONLY),
    )
    @tool_errors
    async def get_table_schema(workspace_uuid: UUID | None = None) -> TableSchema:
        return await get_cosmetic_read(workspace_uuid).schema()

    @server.resource(
        "panlab://schema",
        name="schema",
        description="Structure of the primary workspace's cosmetics table.",
        mime_type="application/json",
    )
    @tool_errors
    async def schema_resource() -> str:
        return (await get_cosmetic_read().schema()).model_dump_json()

    @server.tool(
        name="list_cosmetics",
        description=(
            "List cosmetics page by page without filters. limit is 1-100 (default 50), offset is 0 or more. "
            "Returns total, rows {uuid, name, cells} keyed by column UUID and next_offset (null on the last page). "
            + COLUMN_SELECTION_HINT
        ),
        annotations=ToolAnnotations(title="List cosmetics", **READ_ONLY),
    )
    @tool_errors
    async def list_cosmetics(
        limit: int = 50,
        offset: int = 0,
        workspace_uuid: UUID | None = None,
        column_uuids: list[UUID] | None = None,
    ) -> CosmeticPage:
        return await get_cosmetic_read(workspace_uuid).search(None, None, limit, offset, column_uuids=column_uuids)

    @server.tool(
        name="search_cosmetics",
        description=SEARCH_DESCRIPTION + TABLE_WORKSPACE_HINT,
        annotations=ToolAnnotations(title="Search cosmetics", **READ_ONLY),
    )
    @tool_errors
    async def search_cosmetics(
        filter: FilterSpec | None = None,
        sort: list[SortRule] | None = None,
        limit: int = 50,
        offset: int = 0,
        totals: list[TotalRule] | None = None,
        workspace_uuid: UUID | None = None,
        column_uuids: list[UUID] | None = None,
        preset_id: UUID | None = None,
    ) -> CosmeticPage:
        return await get_cosmetic_read(workspace_uuid).search(
            filter, sort, limit, offset, totals, column_uuids, preset_id=preset_id
        )

    @server.tool(
        name="get_cosmetic",
        description=(
            "Return one cosmetic by row UUID as {uuid, name, cells}. Fails for an unknown or foreign row UUID. "
            + COLUMN_SELECTION_HINT
        ),
        annotations=ToolAnnotations(title="Get cosmetic", **READ_ONLY),
    )
    @tool_errors
    async def get_cosmetic(
        row: UUID, workspace_uuid: UUID | None = None, column_uuids: list[UUID] | None = None
    ) -> CosmeticRow:
        return await get_cosmetic_read(workspace_uuid).row(row, column_uuids)
