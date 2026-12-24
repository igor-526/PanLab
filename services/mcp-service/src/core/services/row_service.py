from uuid import UUID

from core.protocols.repositories import RowRepositoryProtocol
from core.protocols.utils import TokenProtocol
from core.schemas import CellInput, Created, Done


class RowService:
    """Запись строк и ячеек таблицы косметики."""

    def __init__(self, rows: RowRepositoryProtocol, token: TokenProtocol) -> None:
        self._rows = rows
        self._token = token

    async def create(self, name: str) -> Created:
        return await self._rows.create(self._token.current(), name)

    async def rename(self, row: UUID, name: str) -> Done:
        await self._rows.rename(self._token.current(), row, name)
        return Done(ok=True)

    async def delete(self, row: UUID) -> Done:
        await self._rows.delete(self._token.current(), row)
        return Done(ok=True)

    async def write_cell(self, row: UUID, column: UUID, value: CellInput) -> Done:
        await self._rows.write_cell(self._token.current(), row, column, value)
        return Done(ok=True)
