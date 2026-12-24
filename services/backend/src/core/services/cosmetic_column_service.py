import re
from uuid import UUID, uuid7

from core.entities import CellValue, CosmeticColumn, DictionaryOption
from core.exceptions import ClientError
from core.protocols.repositories import CosmeticColumnRepositoryProtocol, CosmeticRepositoryProtocol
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
        used = {c.key for c in columns if current is None or c.id != current.id}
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

    @staticmethod
    def _options(
        data: ColumnSettings, existing: list[DictionaryOption] | None = None
    ) -> list[DictionaryOption] | None:
        if data.options is None:
            return None
        known = {option.uuid for option in existing or []}
        result = []
        for option in data.options:
            if option.uuid is not None and option.uuid not in known:
                raise ClientError("Вариант не принадлежит этому справочнику. Обновите таблицу")
            result.append(DictionaryOption(uuid=option.uuid or uuid7(), label=option.label))
        return result

    async def create(self, workspace: UUID, data: ColumnSettings) -> None:
        title = CosmeticColumn.validate_title(data.title)
        columns = await self._columns.all(workspace)
        position = columns[-1].position + 1 if columns else 0
        item = CosmeticColumn(
            title=title,
            key=self._key(title, columns),
            position=position,
            options=self._options(data),
            **data.model_dump(exclude={"title", "options"}),
        )
        await self._columns.create(workspace, item)

    async def change(
        self, workspace: UUID, column: UUID, data: ColumnSettings, rows: CosmeticRepositoryProtocol
    ) -> None:
        current = await self._columns.get_for_update(workspace, column)
        if current is None:
            raise ClientError("Колонка не найдена")
        if current.type != data.type:
            raise ClientError("Тип колонки нельзя изменить")
        title = CosmeticColumn.validate_title(data.title)
        columns = await self._columns.all(workspace)
        item = CosmeticColumn(
            id=current.id,
            title=title,
            key=self._key(title, columns, current),
            position=current.position,
            pinned=current.pinned,
            options=self._options(data, current.options),
            **data.model_dump(exclude={"title", "options"}),
        )
        ordered = [str(option.uuid) for option in item.options or []]
        removed = {str(option.uuid) for option in current.options or []}.difference(ordered)
        single = current.multiple is True and item.multiple is False
        if removed or single:
            changes: dict[UUID, CellValue] = {}
            for row, value in (await rows.column_values(workspace, column)).items():
                selected = set(value) if isinstance(value, list) else set()
                if removed & selected:
                    changes[row] = None
                elif single and len(selected) > 1:
                    changes[row] = [next(key for key in ordered if key in selected)]
            await rows.update_column_values(workspace, column, changes)
        await self._columns.update(workspace, item)

    async def reorder(self, workspace: UUID, uuids: list[UUID]) -> None:
        columns = await self._columns.all(workspace)
        if len(uuids) != len(columns) or set(uuids) != {c.id for c in columns}:
            raise ClientError("Укажите все дополнительные колонки по одному разу")
        await self._columns.reorder(workspace, uuids)

    async def pin(self, workspace: UUID, column: UUID, pinned: bool) -> None:
        if not await self._columns.pin(workspace, column, pinned):
            raise ClientError("Колонка не найдена")

    async def delete(self, workspace: UUID, column: UUID) -> None:
        if not await self._columns.delete(workspace, column):
            raise ClientError("Колонка не найдена")
