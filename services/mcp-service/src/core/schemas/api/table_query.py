from typing import Literal
from uuid import UUID

from pydantic import ConfigDict, Field

from core.entities import FilterOperator, LogicOperator, SortDirection
from core.schemas.baseschema import BaseSchema

type FilterValue = str | int | float | bool | list[str]


class FilterCondition(BaseSchema):
    """Одно условие фильтра: колонка, действие и значение."""

    model_config = ConfigDict(extra="forbid")
    logic: LogicOperator | None = Field(
        default=None, description="Связка с предыдущим условием группы: and или or. Null у первого условия"
    )
    column: UUID = Field(
        default=..., description="UUID колонки из get_table_schema. Нулевой UUID означает наименование"
    )
    operator: FilterOperator = Field(default=..., description="Действие, допустимое для типа колонки")
    value: FilterValue = Field(
        default=...,
        description="Значение по типу колонки. Для справочника список UUID вариантов, для boolean true или false",
    )


class FilterGroup(BaseSchema):
    """Группа условий, внутри которой and приоритетнее or."""

    model_config = ConfigDict(extra="forbid")
    logic: LogicOperator | None = Field(
        default=None, description="Связка с предыдущей группой: and или or. Null у первой группы"
    )
    conditions: list[FilterCondition] = Field(default=..., description="От 1 до 20 условий группы")


class FilterSpec(BaseSchema):
    """Фильтр из групп условий. Пустой список групп пропускает все строки."""

    model_config = ConfigDict(extra="forbid")
    groups: list[FilterGroup] = Field(default_factory=list, description="До 10 групп условий по порядку")


class SortRule(BaseSchema):
    """Правило сортировки по одной колонке, пустые значения всегда в конце."""

    model_config = ConfigDict(extra="forbid")
    column: UUID = Field(default=..., description="UUID колонки. Нулевой UUID означает наименование")
    direction: SortDirection = Field(default=..., description="asc по возрастанию, desc по убыванию")


class Pagination(BaseSchema):
    """Границы страницы. Допустимый диапазон проверяет backend."""

    model_config = ConfigDict(extra="forbid")
    limit: int = Field(default=..., description="Число строк на странице")
    offset: int = Field(default=..., description="Сколько подходящих строк пропустить")


class TotalRule(BaseSchema):
    """Итог колонки по строкам, подходящим под фильтр."""

    model_config = ConfigDict(extra="forbid")
    column: UUID = Field(default=..., description="UUID колонки из get_table_schema, без агрегатов в формуле")
    function: Literal[
        "sum", "avg", "min", "max", "count", "count_distinct", "count_true", "count_empty", "count_false"
    ] = Field(default=..., description="Функция итога, допустимая для типа колонки")


class TableSelection(BaseSchema):
    """Фильтр, сортировка, колонки и итоги для выборки или пресета."""

    model_config = ConfigDict(extra="forbid")
    filter: FilterSpec = Field(default_factory=FilterSpec, description="Фильтр по группам условий")
    sort: list[SortRule] = Field(default_factory=list, description="Правила сортировки по порядку")
    totals: list[TotalRule] = Field(default_factory=list, description="Итоги по всем строкам фильтра")
    column_uuids: list[UUID] | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
        description="UUID видимых колонок, значение null означает все колонки",
    )


class TableQuery(TableSelection):
    """Страница прямой выборки или выборки по пресету."""

    pagination: Pagination = Field(default=..., description="Границы страницы")
    preset_id: UUID | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
        description="UUID пресета. При указании пресета учитываются только границы страницы",
    )
