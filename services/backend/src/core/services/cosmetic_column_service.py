import re
from uuid import UUID

from core.entities import CosmeticColumn
from core.exceptions import ClientError
from core.protocols.repositories import CosmeticColumnRepositoryProtocol
from core.schemas.api import ColumnKey, ColumnSettings


class CosmeticColumnService:
    _translit = str.maketrans(
        dict(
            zip(
                "абвгдеёжзийклмнопрстуфхцчшщъыьэюя",
                "a b v g d e e zh z i y k l m n o p r s t u f kh ts ch sh shch  y  e yu ya".split(" "),
                strict=True,
            )
        )
    )

    def __init__(self, columns: CosmeticColumnRepositoryProtocol) -> None:
        self._columns = columns

    @classmethod
    def _key(cls, title: str, columns: list[CosmeticColumn], current: CosmeticColumn | None = None) -> str:
        if current and current.title == title:
            return current.key
        used = {c.key for c in columns if c is not current}
        used.add("name")
        raw = title.lower().translate(cls._translit)
        base = re.sub("[^a-z0-9]+", "_", raw).strip("_") or "column"
        key = base
        suffix = 2
        while key in used:
            key = f"{base}_{suffix}"
            suffix += 1
        if len(key) > 2048:
            raise ClientError("Слишком длинный ключ. Сократите название колонки")
        return key

    @staticmethod
    def _find(columns: list[CosmeticColumn], column: UUID) -> CosmeticColumn:
        for item in columns:
            if item.id == column:
                return item
        raise ClientError("Колонка не найдена")

    async def preview(self, workspace: UUID, name: str, column: UUID | None) -> ColumnKey:
        title = CosmeticColumn.validate_title(name)
        columns = await self._columns.all(workspace)
        current = self._find(columns, column) if column else None
        return ColumnKey(key=self._key(title, columns, current))

    async def create(self, workspace: UUID, data: ColumnSettings) -> None:
        title = CosmeticColumn.validate_title(data.title)
        columns = await self._columns.all(workspace)
        position = columns[-1].position + 1 if columns else 0
        item = CosmeticColumn(
            title=title, key=self._key(title, columns), position=position, **data.model_dump(exclude={"title"})
        )
        await self._columns.create(workspace, item)

    async def change(self, workspace: UUID, column: UUID, data: ColumnSettings) -> None:
        columns = await self._columns.all(workspace)
        current = self._find(columns, column)
        if current.type != data.type:
            raise ClientError("Тип колонки нельзя изменить")
        title = CosmeticColumn.validate_title(data.title)
        item = CosmeticColumn(
            id=current.id,
            title=title,
            key=self._key(title, columns, current),
            position=current.position,
            pinned=current.pinned,
            **data.model_dump(exclude={"title"}),
        )
        await self._columns.update(workspace, item)

    async def reorder(self, workspace: UUID, uuids: list[UUID]) -> None:
        columns = await self._columns.all(workspace)
        if len(uuids) != len(columns) or set(uuids) != {c.id for c in columns}:
            raise ClientError("Укажите все дополнительные колонки по одному разу")
        await self._columns.reorder(workspace, uuids)

    async def pin(self, workspace: UUID, column: UUID, pinned: bool) -> None:
        current = await self._columns.get(workspace, column)
        if current is None:
            raise ClientError("Колонка не найдена")
        current.pinned = pinned
        await self._columns.update(workspace, current)

    async def delete(self, workspace: UUID, column: UUID) -> None:
        if not await self._columns.delete(workspace, column):
            raise ClientError("Колонка не найдена")
