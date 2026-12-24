from uuid import UUID

from core.entities import CellValue, CosmeticColumn
from core.exceptions import ClientError
from core.protocols.repositories import CosmeticColumnRepositoryProtocol, CosmeticRepositoryProtocol


class CosmeticCellService:
    def __init__(self, rows: CosmeticRepositoryProtocol, columns: CosmeticColumnRepositoryProtocol) -> None:
        self._rows = rows
        self._columns = columns

    async def _load(self, workspace: UUID, column: UUID) -> CosmeticColumn:
        current = await self._columns.get_for_update(workspace, column)
        if current is None:
            raise ClientError("Колонка не найдена")
        if current.formula_expression is not None:
            raise ClientError("Формульную ячейку нельзя изменить напрямую")
        return current

    async def _store(self, workspace: UUID, row: UUID, current: CosmeticColumn, value: CellValue) -> None:
        if not current.editable:
            raise ClientError("Редактирование колонки запрещено")
        if not await self._rows.save_cell(workspace, row, current.id, current.validate_value(value)):
            raise ClientError("Средство не найдено")

    async def save(self, workspace: UUID, row: UUID, column: UUID, data: dict[str, CellValue]) -> None:
        current = await self._load(workspace, column)
        if len(data) != 1 or current.key not in data:
            raise ClientError("Ключ колонки изменился. Обновите таблицу")
        await self._store(workspace, row, current, data[current.key])

    async def write(self, workspace: UUID, row: UUID, column: UUID, value: CellValue) -> None:
        """Запись по UUID колонки для интеграций, у которых нет ключей таблицы."""
        await self._store(workspace, row, await self._load(workspace, column), value)
