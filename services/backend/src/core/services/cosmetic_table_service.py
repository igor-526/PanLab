from uuid import UUID

from core.entities import CellValue, ColumnType, Cosmetic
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
    def _row(row: Cosmetic, columns: list[TableColumn]) -> TableRow:
        path = f"/api/cosmetics/rows/{row.id}"
        values: dict[str, CellValue] = {"name": row.name}
        endpoints = {"name": path}
        for column in columns:
            values[column.key] = row.values.get(column.uuid)
            if column.editable:
                endpoints[column.key] = f"{path}/cells/{column.uuid}"
        return TableRow(uuid=row.id, values=values, endpoints=endpoints)

    async def table(self, workspace: UUID) -> CosmeticTable:
        columns = [
            TableColumn(uuid=item.id, movable=True, configurable=True, **item.model_dump(exclude={"id", "position"}))
            for item in await self._columns.all(workspace)
        ]
        rows = [self._row(row, columns) for row in await self._rows.all(workspace)]
        return CosmeticTable(columns=[self._name(), *columns], rows=rows)
