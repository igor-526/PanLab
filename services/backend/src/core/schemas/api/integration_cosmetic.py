from uuid import UUID

from pydantic import Field

from core.entities import ColumnType
from core.schemas.baseschema import BaseSchema

from .cosmetic_column import DictionaryOptionOutput, FormulaOutput
from .cosmetic_table import TableTotal

type IntegrationCell = str | int | float | bool | DictionaryOptionOutput | list[DictionaryOptionOutput] | None


class IntegrationColumn(BaseSchema):
    """Колонка таблицы в сжатом виде для LLM-клиента."""

    uuid: UUID = Field(default=..., description="Постоянный UUID колонки, нулевой у наименования")
    title: str = Field(default=..., description="Отображаемое название колонки")
    type: ColumnType = Field(default=..., description="Тип значения колонки")
    editable: bool = Field(default=..., description="Значения можно редактировать")
    pinned: bool = Field(default=..., description="Колонка закреплена при прокрутке")
    multiple: bool | None = Field(default=..., description="Разрешён множественный выбор, null вне справочника")
    options: list[DictionaryOptionOutput] | None = Field(
        default=..., description="Варианты справочника в порядке настроек, null вне справочника"
    )
    formula: FormulaOutput | None = Field(default=..., description="Действующее правило, null для ручной колонки")


class IntegrationSchema(BaseSchema):
    """Колонки таблицы в порядке отображения, наименование первой."""

    columns: list[IntegrationColumn] = Field(
        default=..., description="Все колонки таблицы включая служебное наименование"
    )


class IntegrationRow(BaseSchema):
    """Строка таблицы: наименование и значения по UUID колонок."""

    uuid: UUID = Field(default=..., description="Идентификатор строки")
    name: str = Field(default=..., description="Наименование средства")
    cells: dict[UUID, IntegrationCell] = Field(
        default=...,
        description="Значения по UUID колонок кроме наименования, справочник как {uuid, label}, null если не задано",
    )


class IntegrationQueryResult(BaseSchema):
    """Страница строк после фильтра и сортировки."""

    total: int = Field(default=..., description="Число строк, подходящих под фильтр")
    rows: list[IntegrationRow] = Field(default=..., description="Строки запрошенной страницы")
    totals: list[TableTotal] = Field(default_factory=list, description="Итоги по всем строкам фильтра, если запрошены")
