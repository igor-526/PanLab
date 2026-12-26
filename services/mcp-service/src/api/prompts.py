from mcp.server.mcpserver import MCPServer

from .guides import GUIDES_HINT, UUID_RULE, WORKSPACE_RULE


def register_prompts(server: MCPServer) -> None:
    @server.prompt(
        name="fill_table",
        description="Plan and fill the cosmetics table from a user description or list of products.",
    )
    def fill_table(task: str) -> str:
        return f"""Fill the PanLab cosmetics table. Task from the user: {task}
{UUID_RULE} {WORKSPACE_RULE} {GUIDES_HINT}

Steps:
1. Call get_table_schema to learn the columns, types and dictionary option UUIDs.
2. Missing columns: create them with create_column (dictionary options are passed as {{label}} items).
   Missing dictionary options: add them with set_dictionary_options (keep existing options with their uuid).
3. Check duplicates with search_cosmetics before creating rows.
4. For each product call create_cosmetic, then update_cosmetic_cell for every value, one call per cell.
   Use the value formats from the update_cosmetic_cell description. Formula columns are read-only.
5. Verify with list_cosmetics or get_cosmetic and report what was created. Never delete data unless asked."""

    @server.prompt(
        name="create_formula_column_with_helpers",
        description="Build a computed column from helper columns the agent fills in, validating every formula.",
    )
    def create_formula_column_with_helpers(goal: str) -> str:
        return f"""Create a formula column for this goal: {goal}
{UUID_RULE} {WORKSPACE_RULE}

Steps:
1. Call get_guide with topic formulas and get_table_schema (source columns are referenced by title,
   titles must be unique).
2. A formula can read plain columns and other formula columns of its row, so split complex logic into steps:
   create intermediate formula columns first (create_formula_column) and reference them by title. Only values
   you must supply yourself (for example a normalized number) need a plain column filled with update_cosmetic_cell.
   For several columns at once use apply_batch and read its batch guide: formulas can refer to columns created
   earlier in the same batch by alias.
3. For the final formula call validate_formula and read errors and preview. Fix the expression until valid=true
   and the preview values match what you expect by hand. Check every expression this way before saving.
4. Create the final column with create_formula_column, referencing helpers with col("Helper title").
   A cycle is rejected with the chain of titles.
5. Check the result with list_cosmetics or get_cosmetic, compare it with hand-calculated values and report
   the formula.
6. If the formula must change later, use update_formula. delete_column is refused for columns used by a
   formula and lists all dependent formulas."""

    @server.prompt(
        name="cleanup_columns",
        description="Review the table structure and propose a cleanup of unused or duplicate columns.",
    )
    def cleanup_columns(focus: str = "") -> str:
        return f"""Review the PanLab table structure and clean it up. Focus: {focus or "the whole table"}
{UUID_RULE} {WORKSPACE_RULE} {GUIDES_HINT}

Steps:
1. Call get_table_schema and list the columns with their types, formulas and dictionary options.
2. Use search_cosmetics (filter with is-empty style conditions per column) or list_cosmetics to find columns
   with no values and columns that duplicate each other.
3. Propose the changes to the user and wait for confirmation: delete_column for unused columns,
   update_column to rename, reorder_columns and pin_column for layout, set_dictionary_options to merge options.
4. Execute only what the user confirmed. delete_column is destructive and is refused for columns that a formula uses,
   so change or delete the dependent formula first.
5. Call get_table_schema again and summarize the result."""
