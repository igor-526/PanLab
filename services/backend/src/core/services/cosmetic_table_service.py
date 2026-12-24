from uuid import UUID

from core.entities import OPERATORS_BY_TYPE, CellValue, ColumnType, Cosmetic, CosmeticColumn
from core.exceptions import ClientError
from core.protocols.repositories import CosmeticColumnRepositoryProtocol, CosmeticRepositoryProtocol
from core.schemas.api import (
    ColumnStyle,
    CosmeticTable,
    FormulaIssue,
    FormulaOutput,
    FormulaPreview,
    FormulaPreviewRequest,
    FormulaPreviewRow,
    TableColumn,
    TableQuery,
    TableRow,
)

from .cosmetic_column_service import CosmeticColumnService
from .formula_service import CompiledFormula, FormulaService
from .table_query_service import TableQueryService


class CosmeticTableService:
    def __init__(self, rows: CosmeticRepositoryProtocol, columns: CosmeticColumnRepositoryProtocol) -> None:
        self._rows = rows
        self._columns = columns

    @staticmethod
    def _name() -> TableColumn:
        style = ColumnStyle(hint="", align="left", bold=False, italic=False, underline=False)
        return TableColumn(
            uuid=CosmeticColumnService.NAME_ID,
            title=CosmeticColumnService.NAME_TITLE,
            type=ColumnType.TEXT,
            key="name",
            header=style,
            cell=style,
            pinned=True,
            movable=False,
            configurable=False,
            editable=True,
            filterable=True,
            sortable=True,
            operators=OPERATORS_BY_TYPE[ColumnType.TEXT],
            fill=None,
        )

    @staticmethod
    def _evaluate(row: Cosmetic, formula: CompiledFormula) -> tuple[CellValue, FormulaIssue | None]:
        values = {
            key: row.name if key == CosmeticColumnService.NAME_ID else row.values.get(key)
            for key in formula.references
        }
        value, issue = formula.evaluate(values)
        return value, FormulaIssue(kind=issue[0], message=issue[1]) if issue else None

    @classmethod
    def _row(cls, row: Cosmetic, columns: list[CosmeticColumn], formulas: dict[UUID, CompiledFormula]) -> TableRow:
        path = f"/api/cosmetics/rows/{row.id}"
        values: dict[str, CellValue] = {"name": row.name}
        endpoints = {"name": path}
        issues = {}
        for column in columns:
            if formula := formulas.get(column.id):
                values[column.key], issue = cls._evaluate(row, formula)
                if issue is not None:
                    issues[column.key] = issue
                continue
            value = row.values.get(column.id)
            values[column.key] = column.validate_value(value) if column.type == ColumnType.DICTIONARY else value
            if column.editable:
                endpoints[column.key] = f"{path}/cells/{column.id}"
        return TableRow(uuid=row.id, values=values, endpoints=endpoints, formula_issues=issues)

    async def _layout(
        self, workspace: UUID
    ) -> tuple[
        list[CosmeticColumn], dict[UUID, tuple[str, ColumnType]], dict[UUID, CompiledFormula], list[TableColumn]
    ]:
        items = await self._columns.all_for_read(workspace)
        sources = CosmeticColumnService.formula_sources(items)
        formulas = {}
        columns = [self._name()]
        for item in items:
            output = None
            if item.formula_expression is not None and item.formula_revision is not None:
                formula = FormulaService.compile(item.formula_expression, item.type, sources, bound=True)
                formulas[item.id] = formula
                output = FormulaOutput(expression=formula.render(sources), revision=item.formula_revision)
            columns.append(
                TableColumn(
                    uuid=item.id,
                    movable=True,
                    configurable=True,
                    filterable=True,
                    sortable=True,
                    operators=OPERATORS_BY_TYPE[item.type],
                    formula=output,
                    **item.model_dump(exclude={"id", "position", "formula_expression", "formula_revision"}),
                )
            )
        return items, sources, formulas, columns

    async def columns(self, workspace: UUID) -> list[TableColumn]:
        return (await self._layout(workspace))[3]

    async def row(self, workspace: UUID, row: UUID) -> CosmeticTable:
        """Одна строка в том же виде, что страница таблицы: колонки и единственная строка."""
        items, sources, formulas, columns = await self._layout(workspace)
        stored = await self._rows.one(workspace, row)
        if stored is None:
            raise ClientError("Средство не найдено")
        return CosmeticTable(
            columns=columns,
            rows=[self._row(stored, items, formulas)],
            total=1,
            limit=1,
            offset=0,
            formula_context=CosmeticColumnService.formula_context(workspace, sources),
        )

    async def table(self, workspace: UUID, query: TableQuery | None = None) -> CosmeticTable:
        query = query or TableQuery()
        page = query.pagination
        items, sources, formulas, columns = await self._layout(workspace)
        predicate = TableQueryService.predicate(query, columns)
        # Пустой список проверяет правила сортировки до чтения строк.
        TableQueryService.order(query, columns, list[TableRow](), lambda row: row.values)
        if query.filter.groups or query.sort:
            # Формулы не хранятся, поэтому фильтр и порядок считаются над вычисленными значениями всех строк.
            found = [self._row(row, items, formulas) for row in await self._rows.all(workspace)]
            found = [row for row in found if predicate(row.values)]
            found = TableQueryService.order(query, columns, found, lambda row: row.values)
            total = len(found)
            rows = found[page.offset : page.offset + page.limit]
        else:
            total = await self._rows.count(workspace)
            stored = await self._rows.all(workspace, limit=page.limit, offset=page.offset)
            rows = [self._row(row, items, formulas) for row in stored]
        return CosmeticTable(
            columns=columns,
            rows=rows,
            total=total,
            limit=page.limit,
            offset=page.offset,
            formula_context=CosmeticColumnService.formula_context(workspace, sources),
        )

    async def formula_preview(self, workspace: UUID, draft: FormulaPreviewRequest) -> FormulaPreview:
        columns = await self._columns.all(workspace)
        formula = CosmeticColumnService.compile_draft(workspace, columns, draft, draft.type, draft.column)
        rows = []
        for row in await self._rows.all(workspace, limit=5):
            value, issue = self._evaluate(row, formula)
            rows.append(FormulaPreviewRow(uuid=row.id, name=row.name, value=value, issue=issue))
        return FormulaPreview(rows=rows)
