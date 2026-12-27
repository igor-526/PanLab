from uuid import UUID

from core.entities import CellValue, ColumnType
from core.exceptions import ClientError
from core.schemas.api import (
    IntegrationCell,
    IntegrationColumn,
    IntegrationQueryResult,
    IntegrationRow,
    IntegrationRowList,
    IntegrationSchema,
    TableColumn,
    TableQuery,
    TableRow,
)

from .cosmetic_table_service import CosmeticTableService


class CosmeticIntegrationService:
    """Проекция таблицы косметики для интеграций: колонки и строки адресуются только по UUID."""

    def __init__(self, table: CosmeticTableService) -> None:
        self._table = table

    @staticmethod
    def _column(column: TableColumn) -> IntegrationColumn:
        return IntegrationColumn(
            uuid=column.uuid,
            title=column.title,
            type=column.type,
            editable=column.editable,
            pinned=column.pinned,
            multiple=column.multiple,
            options=column.options,
            formula=column.formula,
        )

    @staticmethod
    def _cell(column: TableColumn, value: CellValue) -> IntegrationCell:
        if column.type != ColumnType.DICTIONARY:
            return None if isinstance(value, list) else value
        labels = {str(option.uuid): option for option in column.options or []}
        keys = value if isinstance(value, list) else []
        chosen = [labels[key] for key in keys if key in labels]
        if not chosen:
            return None
        return chosen if column.multiple else chosen[0]

    @classmethod
    def _row(cls, row: TableRow, columns: list[TableColumn]) -> IntegrationRow:
        cells = {column.uuid: cls._cell(column, row.values.get(column.key)) for column in columns[1:]}
        name = row.values.get("name")
        return IntegrationRow(uuid=row.uuid, name=name if isinstance(name, str) else "", cells=cells)

    async def schema(self, workspace: UUID) -> IntegrationSchema:
        return IntegrationSchema(columns=[self._column(column) for column in await self._table.columns(workspace)])

    async def query(self, workspace: UUID, query: TableQuery) -> IntegrationQueryResult:
        table = await self._table.table(workspace, query)
        columns = table.visible_columns()
        rows = [self._row(row, columns) for row in table.rows]
        return IntegrationQueryResult(total=table.total, rows=rows, totals=table.totals)

    async def row(self, workspace: UUID, row: UUID, column_uuids: list[UUID] | None = None) -> IntegrationRow:
        table = await self._table.row(workspace, row, column_uuids)
        return self._row(table.rows[0], table.visible_columns())

    async def rows(
        self, workspace: UUID, rows: list[UUID], column_uuids: list[UUID] | None = None
    ) -> IntegrationRowList:
        result = []
        for index, row in enumerate(rows):
            try:
                result.append(await self.row(workspace, row, column_uuids))
            except ClientError as error:
                raise ClientError(f"Строка #{index}: {error.detail}") from error
        return IntegrationRowList(rows=result)
