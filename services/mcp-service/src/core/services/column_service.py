from uuid import UUID

from core.entities import ColumnType
from core.protocols.repositories import ColumnRepositoryProtocol
from core.protocols.utils import TokenProtocol
from core.schemas import ColumnChanges, ColumnCreate, Created, Done, OptionInput, OptionList


class ColumnService:
    """Изменение колонок и справочников таблицы косметики."""

    def __init__(self, columns: ColumnRepositoryProtocol, token: TokenProtocol) -> None:
        self._columns = columns
        self._token = token

    async def create(
        self,
        title: str,
        column_type: ColumnType,
        editable: bool,
        multiple: bool | None,
        options: list[OptionInput] | None,
    ) -> Created:
        data = ColumnCreate(title=title, type=column_type, editable=editable, multiple=multiple, options=options)
        return await self._columns.create(self._token.current(), data)

    async def update(self, column: UUID, changes: ColumnChanges) -> Done:
        await self._columns.update(self._token.current(), column, changes)
        return Done(ok=True)

    async def delete(self, column: UUID) -> Done:
        await self._columns.delete(self._token.current(), column)
        return Done(ok=True)

    async def reorder(self, uuids: list[UUID]) -> Done:
        await self._columns.reorder(self._token.current(), uuids)
        return Done(ok=True)

    async def pin(self, column: UUID, pinned: bool) -> Done:
        await self._columns.pin(self._token.current(), column, pinned)
        return Done(ok=True)

    async def set_options(self, column: UUID, options: list[OptionInput]) -> OptionList:
        return await self._columns.set_options(self._token.current(), column, options)
