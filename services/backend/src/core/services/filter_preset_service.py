from collections.abc import Awaitable, Callable
from uuid import UUID, uuid7

from core.entities import FilterOperator, LogicOperator
from core.exceptions import ClientError, FilterPresetNotFoundError
from core.protocols.repositories import FilterPresetRepositoryProtocol
from core.schemas.api import (
    FilterCondition,
    FilterGroup,
    FilterPresetCreate,
    FilterPresetDetail,
    FilterPresetInfo,
    FilterSpec,
    TableQuery,
    TableSelection,
)


class FilterPresetService:
    """Управляет снимками настроек таблицы в пределах воркспейса."""

    def __init__(self, presets: FilterPresetRepositoryProtocol) -> None:
        self._presets = presets

    async def list_presets(self, workspace: UUID) -> list[FilterPresetInfo]:
        return await self._presets.list_presets(workspace)

    async def get(self, workspace: UUID, preset_id: UUID) -> FilterPresetDetail:
        preset = await self._presets.get(workspace, preset_id)
        if preset is None:
            raise FilterPresetNotFoundError()
        return preset

    async def lock_workspace(self, workspace: UUID) -> None:
        """Сериализует очистку ссылок и проверку новых снимков."""
        await self._presets.lock_workspace(workspace)

    async def _check_name(self, workspace: UUID, name: str, except_id: UUID | None = None) -> None:
        if "\x00" in name:
            raise ClientError("Имя пресета не должно содержать нулевой символ")
        if await self._presets.name_taken(workspace, name.casefold(), except_id):
            raise ClientError("Пресет с таким именем уже существует")

    async def create(
        self, workspace: UUID, data: FilterPresetCreate, validate: Callable[[UUID, TableSelection], Awaitable[None]]
    ) -> UUID:
        await self.lock_workspace(workspace)
        await self._check_name(workspace, data.name)
        await validate(workspace, data)
        for group in data.filter.groups:
            for condition in group.conditions:
                if condition.operator in {FilterOperator.IN, FilterOperator.NOT_IN} and isinstance(
                    condition.value, list
                ):
                    condition.value = [str(UUID(value)) for value in condition.value]
        preset = FilterPresetDetail(uuid=uuid7(), **data.model_dump())
        await self._presets.create(workspace, preset)
        return preset.uuid

    async def rename(self, workspace: UUID, preset_id: UUID, name: str) -> None:
        await self.lock_workspace(workspace)
        await self.get(workspace, preset_id)
        await self._check_name(workspace, name, preset_id)
        await self._presets.rename(workspace, preset_id, name)

    async def delete(self, workspace: UUID, preset_id: UUID) -> None:
        await self.lock_workspace(workspace)
        if not await self._presets.delete(workspace, preset_id):
            raise FilterPresetNotFoundError()

    async def resolve(self, workspace: UUID, preset_id: UUID, query: TableQuery) -> TableQuery:
        # До чтения схемы держим общую блокировку, чтобы снимок и его колонки не разошлись.
        await self._presets.lock_workspace(workspace, read=True)
        preset = await self.get(workspace, preset_id)
        return TableQuery(
            pagination=query.pagination,
            column_uuids=preset.column_uuids or None,
            filter=preset.filter,
            sort=preset.sort,
            totals=preset.totals if preset.filter.groups else [],
        )

    @staticmethod
    def _clean_sequence[T: (FilterCondition, FilterGroup)](items: list[T], clean: Callable[[T], T | None]) -> list[T]:
        # Удаление первого элемента цепочки «И» сохраняет связь «ИЛИ» всей цепочки.
        result: list[T] = []
        new_chain = True
        for item in items:
            if item.logic == LogicOperator.OR:
                new_chain = True
            kept = clean(item)
            if kept is not None:
                logic = (LogicOperator.OR if new_chain else LogicOperator.AND) if result else None
                result.append(kept.model_copy(update={"logic": logic}))
                new_chain = False
        return result

    @classmethod
    def _clean_filter(cls, spec: FilterSpec, column: UUID, removed: set[str] | None) -> FilterSpec:
        def clean_condition(condition: FilterCondition) -> FilterCondition | None:
            if condition.column != column:
                return condition
            if removed is None:
                return None
            if condition.operator not in {FilterOperator.IN, FilterOperator.NOT_IN} or not isinstance(
                condition.value, list
            ):
                return condition
            values = [value for value in condition.value if value not in removed]
            return condition.model_copy(update={"value": values}) if values else None

        def clean_group(group: FilterGroup) -> FilterGroup | None:
            conditions = cls._clean_sequence(group.conditions, clean_condition)
            return group.model_copy(update={"conditions": conditions}) if conditions else None

        return FilterSpec(groups=cls._clean_sequence(spec.groups, clean_group))

    async def clean_column(self, workspace: UUID, column: UUID, removed: set[str] | None = None) -> None:
        """Обновляет ссылки после удаления колонки или её вариантов под блокировкой воркспейса."""
        for preset in await self._presets.snapshots(workspace):
            columns, sort, totals = preset.column_uuids, preset.sort, preset.totals
            if removed is None:
                if columns is not None and column in columns:
                    columns = [key for key in columns if key != column]
                    if columns == [UUID(int=0)]:
                        columns = []
                sort = [rule for rule in sort if rule.column != column]
                totals = [rule for rule in totals if rule.column != column]
            snapshot = TableSelection(
                column_uuids=columns,
                sort=sort,
                totals=totals,
                filter=self._clean_filter(preset.filter, column, removed),
            )
            if snapshot.model_dump() != preset.model_dump(exclude={"uuid", "name"}):
                await self._presets.save_snapshot(workspace, preset.uuid, snapshot)
