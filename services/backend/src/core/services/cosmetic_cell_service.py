from uuid import UUID

from core.entities import CellValue
from core.exceptions import ClientError
from core.protocols.repositories import CosmeticColumnRepositoryProtocol, CosmeticRepositoryProtocol


class CosmeticCellService:
    def __init__(self, rows: CosmeticRepositoryProtocol, columns: CosmeticColumnRepositoryProtocol) -> None:
        self._rows = rows
        self._columns = columns

    async def save(self, workspace: UUID, row: UUID, column: UUID, data: dict[str, CellValue]) -> None:
        current = await self._columns.get_for_update(workspace, column)
        if current is None:
            raise ClientError("Колонка не найдена")
        if current.formula_expression is not None:
            raise ClientError("Формульную ячейку нельзя изменить напрямую")
        if len(data) != 1 or current.key not in data:
            raise ClientError("Ключ колонки изменился. Обновите таблицу")
        if not current.editable:
            raise ClientError("Редактирование колонки запрещено")
        value = current.validate_value(data[current.key])
        if not await self._rows.save_cell(workspace, row, column, value):
            raise ClientError("Средство не найдено")
