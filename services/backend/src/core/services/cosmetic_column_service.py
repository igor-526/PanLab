import json
import re
from hashlib import sha256
from uuid import UUID, uuid7

from core.entities import CellValue, ColumnType, CosmeticColumn, DictionaryOption
from core.exceptions import ClientError
from core.protocols.repositories import CosmeticColumnRepositoryProtocol, CosmeticRepositoryProtocol
from core.schemas.api import ColumnKey, ColumnSettings, FormulaDraft

from .filter_preset_service import FilterPresetService
from .formula_service import CompiledFormula, FormulaPlan, FormulaService


class CosmeticColumnService:
    NAME_ID = UUID(int=0)
    NAME_TITLE = "Наименование"
    _translit = str.maketrans(
        dict(
            zip(
                "абвгдеёжзийклмнопрстуфхцчшщъыьэюя",
                "a b v g d e e zh z i y k l m n o p r s t u f kh ts ch sh shch  y  e yu ya".split(" "),
                strict=True,
            )
        )
    )

    def __init__(self, columns: CosmeticColumnRepositoryProtocol, presets: FilterPresetService) -> None:
        self._columns = columns
        self._presets = presets

    async def lock_schema(self, workspace: UUID) -> None:
        await self._presets.lock_workspace(workspace)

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

    @classmethod
    def formula_sources(cls, columns: list[CosmeticColumn]) -> dict[UUID, tuple[str, ColumnType]]:
        return {
            cls.NAME_ID: (cls.NAME_TITLE, ColumnType.TEXT),
            **{c.id: (c.title, c.type) for c in columns},
        }

    @staticmethod
    def formula_context(workspace: UUID, sources: dict[UUID, tuple[str, ColumnType]]) -> str:
        snapshot = json.dumps(
            [str(workspace), [(str(key), *sources[key]) for key in sorted(sources)]], ensure_ascii=True
        )
        return sha256(snapshot.encode()).hexdigest()

    @staticmethod
    def formula_plan(
        columns: list[CosmeticColumn],
        sources: dict[UUID, tuple[str, ColumnType]],
        draft: tuple[UUID, str, CompiledFormula] | None = None,
    ) -> FormulaPlan:
        """Граф формул таблицы. Черновик заменяет сохранённое правило своей колонки или добавляется новым."""
        items = []
        for item in columns:
            if draft is not None and item.id == draft[0]:
                items.append(draft)
            elif item.formula_expression is not None:
                compiled = FormulaService.compile(item.formula_expression, item.type, sources, bound=True)
                items.append((item.id, item.title, compiled))
        if draft is not None and all(item.id != draft[0] for item in columns):
            items.append(draft)
        return FormulaService.plan(items)

    @classmethod
    def compile_draft(
        cls,
        workspace: UUID,
        columns: list[CosmeticColumn],
        draft: FormulaDraft,
        result_type: ColumnType,
        column: UUID | None = None,
        title: str = "Новая формула",
    ) -> tuple[CompiledFormula, FormulaPlan, UUID]:
        sources = cls.formula_sources(columns)
        if draft.context != cls.formula_context(workspace, sources):
            raise ClientError("Исходные колонки изменились. Обновите таблицу и проверьте ссылки в черновике")
        if column is None:
            if draft.revision is not None:
                raise ClientError("Не указывайте ревизию при создании формулы")
        else:
            current = cls._find(columns, column)
            if current.formula_revision is None:
                raise ClientError("У этой колонки нет формулы")
            if current.type != result_type:
                raise ClientError("Тип результата нельзя изменить")
            if draft.revision != current.formula_revision:
                raise ClientError("Формула уже изменилась. Обновите настройки и сравните их с черновиком")
        compiled = FormulaService.compile(draft.expression, result_type, sources)
        key = column or uuid7()
        return compiled, cls.formula_plan(columns, sources, (key, title, compiled)), key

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

    async def create(self, workspace: UUID, data: ColumnSettings) -> UUID:
        title = CosmeticColumn.validate_title(data.title)
        columns = await self._columns.all(workspace)
        position = columns[-1].position + 1 if columns else 0
        compiled = (
            self.compile_draft(workspace, columns, data.formula, data.type, None, title)[0] if data.formula else None
        )
        item = CosmeticColumn(
            title=title,
            key=self._key(title, columns),
            position=position,
            options=self._options(data),
            formula_expression=compiled.expression if compiled else None,
            formula_revision=1 if compiled else None,
            **data.model_dump(exclude={"title", "options", "formula"}),
        )
        await self._columns.create(workspace, item)
        return item.id

    async def change(
        self, workspace: UUID, column: UUID, data: ColumnSettings, rows: CosmeticRepositoryProtocol
    ) -> None:
        await self.lock_schema(workspace)
        current = await self._columns.get_for_update(workspace, column)
        if current is None:
            raise ClientError("Колонка не найдена")
        if current.type != data.type:
            raise ClientError("Тип колонки нельзя изменить")
        if (current.formula_expression is None) != (data.formula is None):
            raise ClientError("Способ заполнения колонки нельзя изменить")
        title = CosmeticColumn.validate_title(data.title)
        columns = await self._columns.all(workspace)
        compiled = (
            self.compile_draft(workspace, columns, data.formula, data.type, column, title)[0] if data.formula else None
        )
        item = CosmeticColumn(
            id=current.id,
            title=title,
            key=self._key(title, columns, current),
            position=current.position,
            pinned=current.pinned,
            options=self._options(data, current.options),
            formula_expression=compiled.expression if compiled else None,
            formula_revision=current.formula_revision + 1 if current.formula_revision is not None else None,
            **data.model_dump(exclude={"title", "options", "formula"}),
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
        if removed:
            await self._presets.clean_column(workspace, column, removed)

    async def reorder(self, workspace: UUID, uuids: list[UUID]) -> None:
        columns = await self._columns.all(workspace)
        if len(uuids) != len(columns) or set(uuids) != {c.id for c in columns}:
            raise ClientError("Укажите все дополнительные колонки по одному разу")
        await self._columns.reorder(workspace, uuids)

    async def pin(self, workspace: UUID, column: UUID, pinned: bool) -> None:
        if not await self._columns.pin(workspace, column, pinned):
            raise ClientError("Колонка не найдена")

    async def delete(self, workspace: UUID, column: UUID) -> None:
        await self.lock_schema(workspace)
        columns = await self._columns.all(workspace)
        self._find(columns, column)
        plan = self.formula_plan(columns, self.formula_sources(columns))
        dependants = plan.dependents(column)
        if dependants:
            names = ", ".join(f"«{plan.titles[key]}»" for key in dependants)
            raise ClientError(f"Колонка используется в формулах {names}. Сначала измените или удалите эти формулы")
        if not await self._columns.delete(workspace, column):
            raise ClientError("Колонка не найдена")
        await self._presets.clean_column(workspace, column)
