from uuid import UUID

from mcp.server.mcpserver import MCPServer
from mcp_types import ToolAnnotations

from core.entities import ColumnType, GuideTopic
from core.schemas import FormulaChange, FormulaValidation
from depends.services import get_formula_service, get_guide_service

from .errors import tool_errors
from .rows import WRITE

GUIDE_URI = "panlab://formulas/guide"

GUIDE_DESCRIPTION = (
    "Deprecated alias of get_guide with topic formulas. Return the PanLab formula guide: the language (col, col_id, "
    "date, is_empty, ifelse, add_months, operators), result types, limits and worked examples."
)

VALIDATE_DESCRIPTION = """Check a formula draft without changing anything and return {valid, errors, preview}.
Columns are referenced by title with col("Title") (titles must be unique, otherwise use col("Title", "uuid")).
type is the result type: text, integer, decimal, boolean, date, time or datetime (not dictionary).
preview has up to 5 rows with the computed value. valid=false means the formula cannot be saved
(errors explain why, in Russian) or the preview contains a calculation error such as division by zero.
Always validate every formula and look at the preview before calling create_formula_column."""

CREATE_DESCRIPTION = """Validate and create a formula column in one step.
Returns {saved, uuid, errors, warnings, preview}.
If the formula does not parse or its types do not match, nothing is created and errors explains why.
Calculation errors in single rows (for example division by zero) do not block creation and are listed in warnings.
A formula can read only plain columns, not other formula columns. For complex logic create helper plain
columns with create_column, fill them with update_cosmetic_cell, then reference them via col("Helper").
Call get_guide with topic formulas first if you are not sure about the syntax."""

UPDATE_DESCRIPTION = """Change the expression of an existing formula column (the result type cannot change).
Validates first, nothing is saved if the formula is invalid. Returns {saved, uuid: null, errors, warnings, preview}."""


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
    async def validate_formula(expression: str, type: ColumnType) -> FormulaValidation:
        return await get_formula_service().validate(expression, type)

    @server.tool(
        name="create_formula_column",
        description=CREATE_DESCRIPTION,
        annotations=ToolAnnotations(title="Create formula column", **WRITE),
    )
    @tool_errors
    async def create_formula_column(title: str, type: ColumnType, expression: str) -> FormulaChange:
        return await get_formula_service().create(title, type, expression)

    @server.tool(
        name="update_formula",
        description=UPDATE_DESCRIPTION,
        annotations=ToolAnnotations(title="Update formula", idempotent_hint=True, **WRITE),
    )
    @tool_errors
    async def update_formula(column: UUID, expression: str) -> FormulaChange:
        return await get_formula_service().update(column, expression)
