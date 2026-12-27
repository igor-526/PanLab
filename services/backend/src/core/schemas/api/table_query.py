from typing import Any, Literal
from uuid import UUID

from pydantic import ConfigDict, Field, model_validator

from core.entities import FilterOperator, LogicOperator, SortDirection
from core.schemas.baseschema import BaseSchema

type FilterValue = str | int | float | bool | list[str]

DEFAULT_LIMIT = 50
MAX_LIMIT = 100
# Верхняя граница удерживает offset в диапазоне целого типа СУБД.
MAX_OFFSET = 2_147_483_647


class Pagination(BaseSchema):
    """Границы запрашиваемой страницы, общие для всех списковых запросов таблиц."""

    limit: int = Field(default=DEFAULT_LIMIT, ge=1, le=MAX_LIMIT, description="Число строк на странице от 1 до 100")
    offset: int = Field(default=0, ge=0, le=MAX_OFFSET, description="Сколько подходящих строк пропустить с начала")


class FilterCondition(BaseSchema):
    """Одно условие фильтрации: колонка, действие и значение."""

    model_config = ConfigDict(extra="forbid")
    logic: LogicOperator | None = Field(
        default=None, description="Связка с предыдущим условием группы, null у первого условия"
    )
    column: UUID = Field(default=..., description="UUID колонки, нулевой UUID означает наименование")
    operator: FilterOperator = Field(default=..., description="Действие, допустимое для типа колонки")
    value: FilterValue = Field(
        default=...,
        description="Значение по типу колонки, список UUID вариантов для справочника, булево для логического",
    )


class FilterGroup(BaseSchema):
    """Группа условий, внутри которой «и» имеет приоритет над «или»."""

    model_config = ConfigDict(extra="forbid")
    logic: LogicOperator | None = Field(default=None, description="Связка с предыдущей группой, null у первой группы")
    conditions: list[FilterCondition] = Field(default=..., min_length=1, max_length=20, description="Условия группы")


class FilterSpec(BaseSchema):
    """Фильтр из групп условий, пустой список пропускает все строки."""

    model_config = ConfigDict(extra="forbid")
    groups: list[FilterGroup] = Field(default_factory=list, max_length=10, description="Группы условий по порядку")


class SortRule(BaseSchema):
    """Правило сортировки по одной колонке."""

    model_config = ConfigDict(extra="forbid")
    column: UUID = Field(default=..., description="UUID колонки, нулевой UUID означает наименование")
    direction: SortDirection = Field(default=..., description="Направление: asc прямое, desc обратное")


class TotalRule(BaseSchema):
    """Итог колонки по строкам, подходящим под фильтр."""

    model_config = ConfigDict(extra="forbid")
    column: UUID = Field(default=..., description="UUID колонки без агрегатов в формуле")
    function: Literal[
        "sum", "avg", "min", "max", "count", "count_distinct", "count_true", "count_empty", "count_false"
    ] = Field(default=..., description="Функция итога, допустимая для типа колонки")


class TableSelection(BaseSchema):
    """Настройки выборки таблицы без пагинации и поиска."""

    model_config = ConfigDict(extra="forbid")
    column_uuids: list[UUID] | None = Field(
        default=None, description="UUID видимых колонок, null для всех, пустой список для наименования"
    )
    filter: FilterSpec = Field(default_factory=FilterSpec, description="Фильтр по группам условий")
    sort: list[SortRule] = Field(
        default_factory=list, max_length=5, description="Правила сортировки по порядку без повторов колонок"
    )
    totals: list[TotalRule] = Field(
        default_factory=list,
        max_length=10,
        description="Итоги колонок по всем строкам фильтра, допустимы только при активном фильтре",
    )


class TableQuery(TableSelection):
    """Запрос настроенной выборки или страницы сохранённого пресета."""

    pagination: Pagination = Field(default_factory=Pagination, description="Границы страницы")
    preset_id: UUID | None = Field(
        default=None, description="UUID пресета. При его указании из тела запроса учитывается только страница"
    )

    @model_validator(mode="before")
    @classmethod
    def apply_preset_precedence(cls, data: Any) -> Any:
        if isinstance(data, dict) and data.get("preset_id") is not None:
            return {key: data[key] for key in ("preset_id", "pagination") if key in data}
        return data
