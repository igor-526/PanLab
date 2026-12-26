from uuid import UUID

from mcp.server.mcpserver import MCPServer
from mcp_types import ToolAnnotations

from core.entities import ColumnType, GuideTopic
from core.schemas import FormulaChange, FormulaValidation
from depends.services import get_formula_service, get_formula_write_service, get_guide_service

from .errors import tool_errors
from .rows import WRITE

GUIDE_URI = "panlab://formulas/guide"

GUIDE_DESCRIPTION = (
    "Deprecated alias of get_guide with topic formulas. Return the PanLab formula guide: the language (col, col_id, "
    "date, is_empty, ifelse, add_months, aggregates sum, avg, min, max, count, count_distinct, count_true, join, "
    "operators), result types, limits and worked examples."
)

VALIDATE_DESCRIPTION = """Check a formula draft without changing anything.
Returns {valid, errors, preview, aggregates, dependencies, warnings}.
Columns are referenced by title with col("Title") (titles must be unique, otherwise use col("Title", "uuid")).
type is the result type: text, integer, decimal, boolean, date, time or datetime (not dictionary).
preview has up to 5 rows with the computed value. valid=false means the formula cannot be saved
(errors explain why, in Russian) or the preview contains a calculation error such as division by zero.
Aggregates (sum, avg, min, max, count, count_distinct, count_true, join) take one plain column, for example
col("Price") / sum(col("Price")). They are computed once over all rows (rows matching the filter when the table is
read with a filter); aggregates has {expression, value, issue} for each of them, separately from the 5 preview rows.
Always validate every formula and look at the preview before calling create_formula_column."""

CREATE_DESCRIPTION = """Validate and create a formula column in one step.
Returns {saved, uuid, errors, warnings, preview, aggregates, dependencies}.
If the formula does not parse or its types do not match, nothing is created and errors explains why.
Calculation errors in single rows (for example division by zero) do not block creation and are listed in warnings.
A formula can read plain columns and other formula columns of its row (col("Other formula")). Chains are limited
to 8 formulas and 50 formulas per table, a cycle (also through an aggregate) is rejected with the chain of titles.
The answer lists dependencies (sources, then the other formulas of the chain in evaluation order). Inside apply_batch
a formula can read a column created earlier in the same batch: col_id("@alias").
Call get_guide with topic formulas first if you are not sure about the syntax."""

UPDATE_DESCRIPTION = """Change the expression of an existing formula column (the result type cannot change).
Validates first, nothing is saved if the formula is invalid.
Returns {saved, uuid: null, errors, warnings, preview, aggregates, dependencies}."""


def register_formula_tools(server: MCPServer) -> None:
    @server.tool(
        name="get_formula_guide",
        description=GUIDE_DESCRIPTION,
        annotations=ToolAnnotations(title="Get formula guide", read_only_hint=True),
    )
    @tool_errors
    async def get_formula_guide() -> str:
        return get_guide_service().get(GuideTopic.FORMULAS)

    @server.resource(
        GUIDE_URI,
        name="formulas_guide",
        description="PanLab formula guide, same text as get_guide with topic formulas.",
        mime_type="text/markdown",
    )
    @tool_errors
    async def formulas_guide_resource() -> str:
        return get_guide_service().get(GuideTopic.FORMULAS)

    @server.tool(
        name="validate_formula",
        description=VALIDATE_DESCRIPTION,
        annotations=ToolAnnotations(title="Validate formula", read_only_hint=True),
    )
    @tool_errors
    async def validate_formula(
        expression: str, type: ColumnType, workspace_uuid: UUID | None = None
    ) -> FormulaValidation:
        return await get_formula_service(workspace_uuid).validate(expression, type)

    @server.tool(
        name="create_formula_column",
        description=CREATE_DESCRIPTION,
        annotations=ToolAnnotations(title="Create formula column", **WRITE),
    )
    @tool_errors
    async def create_formula_column(
        title: str, type: ColumnType, expression: str, workspace_uuid: UUID | None = None
    ) -> FormulaChange:
        service = await get_formula_write_service(workspace_uuid)
        return await service.create(title, type, expression)

    @server.tool(
        name="update_formula",
        description=UPDATE_DESCRIPTION,
        annotations=ToolAnnotations(title="Update formula", idempotent_hint=True, **WRITE),
    )
    @tool_errors
    async def update_formula(column: UUID, expression: str, workspace_uuid: UUID | None = None) -> FormulaChange:
        service = await get_formula_write_service(workspace_uuid)
        return await service.update(column, expression)
