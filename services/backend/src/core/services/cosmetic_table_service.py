from uuid import UUID

from core.entities import CellValue, ColumnType, Cosmetic, CosmeticColumn
from core.protocols.repositories import CosmeticColumnRepositoryProtocol, CosmeticRepositoryProtocol
from core.schemas.api import ColumnStyle, CosmeticTable, TableColumn, TableRow


class CosmeticTableService:
    def __init__(self, rows: CosmeticRepositoryProtocol, columns: CosmeticColumnRepositoryProtocol) -> None:
        self._rows = rows
        self._columns = columns

    @staticmethod
    def _name() -> TableColumn:
        style = ColumnStyle(hint="", align="left", bold=False, italic=False, underline=False)
        return TableColumn(
            uuid=UUID(int=0),
            title="Наименование",
            type=ColumnType.TEXT,
            key="name",
            header=style,
            cell=style,
            pinned=True,
            movable=False,
            configurable=False,
            editable=True,
            fill=None,
        )

    @staticmethod
    def _row(row: Cosmetic, columns: list[CosmeticColumn]) -> TableRow:
        path = f"/api/cosmetics/rows/{row.id}"
        values: dict[str, CellValue] = {"name": row.name}
        endpoints = {"name": path}
        for column in columns:
            value = row.values.get(column.id)
            values[column.key] = column.validate_value(value) if column.type == ColumnType.DICTIONARY else value
            if column.editable:
                endpoints[column.key] = f"{path}/cells/{column.id}"
        return TableRow(uuid=row.id, values=values, endpoints=endpoints)

    async def table(self, workspace: UUID) -> CosmeticTable:
        items = await self._columns.all_for_read(workspace)
        columns = [
            TableColumn(uuid=item.id, movable=True, configurable=True, **item.model_dump(exclude={"id", "position"}))
            for item in items
        ]
        rows = [self._row(row, items) for row in await self._rows.all(workspace)]
        return CosmeticTable(columns=[self._name(), *columns], rows=rows)
