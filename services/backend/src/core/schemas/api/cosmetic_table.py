from typing import Literal
from uuid import UUID

from pydantic import Field

from core.entities import CellValue, ColumnType, FilterOperator
from core.schemas.baseschema import BaseSchema

from .cosmetic_column import ColumnAppearance, DictionaryOptionOutput, FormulaDraft, FormulaOutput
from .table_query import TableQuery, TotalRule


class CosmeticTableQuery(TableQuery):
    """Запрос веб-таблицы косметики с поиском по наименованию."""

    totals: list[TotalRule] = Field(
        default_factory=list,
        max_length=10,
        description="Итоги колонок по всем подходящим строкам, допустимы при активном фильтре или поиске",
    )
    search: str = Field(
        default="",
        description=(
            "Регулярное выражение по наименованию без учёта регистра, до 256 символов. Пустая строка отключает поиск"
        ),
    )


class TableColumn(ColumnAppearance):
    """Настройки и возможности колонки таблицы."""

    uuid: UUID = Field(default=..., description="Постоянный UUID колонки, нулевой у наименования")
    key: str = Field(default=..., description="Актуальный ключ в значениях и адресах строки")
    pinned: bool = Field(default=..., description="Колонка закреплена при прокрутке")
    movable: bool = Field(default=..., description="Порядок колонки можно изменить")
    configurable: bool = Field(default=..., description="Пользователю доступны настройки колонки")
    filterable: bool = Field(default=False, description="Доступна фильтрация по колонке")
    sortable: bool = Field(default=False, description="Доступна сортировка по колонке")
    operators: list[FilterOperator] = Field(
        default_factory=list, description="Допустимые действия фильтра для типа колонки, пусто без фильтрации"
    )
    options: list[DictionaryOptionOutput] | None = Field(
        default=None, description="Варианты в порядке настроек, null вне справочника"
    )
    formula: FormulaOutput | None = Field(default=None, description="Действующее правило, null для ручной колонки")


class FormulaIssue(BaseSchema):
    """Пояснение к пустому результату или ошибка вычисления в одной ячейке."""

    kind: Literal["empty", "error"] = Field(
        default=..., description="Пустой результат с пояснением (empty) или ошибка вычисления (error)"
    )
    message: str = Field(default=..., description="Причина для показа пользователю")


class TableRow(BaseSchema):
    """Значения строки и действия над отдельными ячейками."""

    uuid: UUID = Field(default=..., description="Идентификатор строки")
    values: dict[str, CellValue] = Field(
        default=...,
        description="Значения по ключам колонок, UUID в справочниках, время в UTC, null если не задано",
    )
    endpoints: dict[str, str] = Field(default=..., description="Адреса POST для редактируемых ячеек по ключам колонок")
    formula_issues: dict[str, FormulaIssue] = Field(
        default_factory=dict, description="Пояснения только к формульным ячейкам по текущим ключам"
    )


class FormulaAggregate(BaseSchema):
    """Значение агрегата, общее для всех строк области запроса."""

    expression: str = Field(default=..., description='Читаемая запись агрегата, например sum(col("Цена"))')
    value: CellValue = Field(default=..., description="Значение агрегата либо null при пустоте или ошибке")
    issue: FormulaIssue | None = Field(default=..., description="Причина пустоты или ошибки, null без пояснения")


class TableTotal(BaseSchema):
    """Итог колонки по строкам, подходящим под фильтр."""

    column: UUID = Field(default=..., description="UUID колонки итога")
    function: str = Field(default=..., description="Функция итога")
    value: CellValue = Field(default=..., description="Значение итога либо null при пустоте или ошибке")
    issue: FormulaIssue | None = Field(default=..., description="Причина пустоты или ошибки, null без пояснения")


class CosmeticTable(BaseSchema):
    """Описание колонок и данные личной таблицы средств."""

    columns: list[TableColumn] = Field(default=..., description="Полный каталог колонок в порядке отображения")
    visible_column_uuids: list[UUID] | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
        description="UUID видимых колонок в порядке таблицы, включая наименование. Отсутствует при полном запросе",
    )
    rows: list[TableRow] = Field(default=..., description="Строки запрошенной страницы после фильтра и сортировки")
    total: int = Field(default=..., description="Число строк личного пространства, подходящих под фильтр")
    limit: int = Field(default=..., description="Применённый размер страницы")
    offset: int = Field(default=..., description="Применённое смещение страницы в подходящих строках")
    formula_context: str = Field(default=..., description="Непрозрачный отпечаток доступных источников формул")
    totals: list[TableTotal] = Field(
        default_factory=list, description="Запрошенные итоги по всем строкам фильтра, пусто без запроса"
    )

    def visible_columns(self) -> list[TableColumn]:
        """Колонки, для которых ответ содержит данные строк."""
        if self.visible_column_uuids is None:
            return self.columns
        by_uuid = {column.uuid: column for column in self.columns}
        return [by_uuid[uuid] for uuid in self.visible_column_uuids]


class FormulaPreviewRequest(FormulaDraft):
    """Правило на проверку до создания или изменения колонки."""

    type: ColumnType = Field(default=..., description="Скалярный тип результата, при правке совпадает с сохранённым")
    column: UUID | None = Field(default=None, description="UUID формульной колонки, null при создании")


class FormulaPreviewRow(BaseSchema):
    """Результат черновика по данным одного средства."""

    uuid: UUID = Field(default=..., description="Идентификатор строки, использованной для расчёта")
    name: str = Field(default=..., description="Наименование средства")
    value: CellValue = Field(default=..., description="Результат с типом колонки либо null при пустоте или ошибке")
    issue: FormulaIssue | None = Field(default=..., description="Причина пустоты или ошибки, null без пояснения")


class FormulaDependency(BaseSchema):
    """Колонка, от которой зависит формула."""

    uuid: UUID = Field(default=..., description="UUID колонки")
    title: str = Field(default=..., description="Актуальное название колонки")
    formula: bool = Field(default=..., description="Колонка сама является формулой")


class FormulaPreview(BaseSchema):
    """До пяти примеров расчёта в порядке строк таблицы."""

    rows: list[FormulaPreviewRow] = Field(default=..., description="Первые строки или пустой список без данных")
    aggregates: list[FormulaAggregate] = Field(
        default_factory=list, description="Значения агрегатов формулы по всей таблице"
    )
    dependencies: list[FormulaDependency] = Field(
        default_factory=list, description="Прямые источники, затем остальные формулы цепочки в порядке вычисления"
    )
    warnings: list[str] = Field(default_factory=list, description="Предупреждения о зависимых формулах, до пяти")
