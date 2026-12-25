from uuid import UUID

from pydantic import Field

from core.schemas.baseschema import BaseSchema


class Option(BaseSchema):
    """Вариант справочника."""

    uuid: UUID = Field(default=..., description="UUID варианта")
    label: str = Field(default=..., description="Название варианта")


class Issue(BaseSchema):
    """Пояснение к пустому результату или ошибке."""

    kind: str = Field(default=..., description="empty для объяснимой пустоты, error для ошибки вычисления")
    message: str = Field(default=..., description="Причина на русском языке")


class Formula(BaseSchema):
    """Правило формульной колонки."""

    expression: str = Field(default=..., description="Текст выражения")
    revision: int = Field(default=..., description="Ревизия правила, начиная с 1")


class Column(BaseSchema):
    """Колонка таблицы косметики."""

    uuid: UUID = Field(default=..., description="UUID колонки, нулевой у наименования")
    title: str = Field(default=..., description="Название колонки")
    type: str = Field(default=..., description="Тип значения")
    editable: bool = Field(default=..., description="Значения можно редактировать")
    pinned: bool = Field(default=..., description="Колонка закреплена")
    multiple: bool | None = Field(default=..., description="Множественный выбор, null вне справочника")
    options: list[Option] | None = Field(default=..., description="Варианты справочника, null вне справочника")
    formula: Formula | None = Field(default=..., description="Правило формулы, null для ручной колонки")


class TableSchema(BaseSchema):
    """Структура таблицы косметики."""

    columns: list[Column] = Field(default=..., description="Колонки в порядке таблицы, наименование первой")


class CosmeticRow(BaseSchema):
    """Строка таблицы: наименование и значения по UUID колонок."""

    uuid: UUID = Field(default=..., description="UUID строки")
    name: str = Field(default=..., description="Наименование средства")
    cells: dict[UUID, str | int | float | bool | Option | list[Option] | None] = Field(
        default=..., description="Значения по UUID колонок, null если не задано"
    )


class Total(BaseSchema):
    """Итог колонки по всем строкам фильтра."""

    column: UUID = Field(default=..., description="UUID колонки")
    function: str = Field(default=..., description="Функция итога")
    value: str | int | float | bool | None = Field(default=..., description="Значение итога или null")
    issue: Issue | None = Field(default=..., description="Причина пустоты или ошибки, null без пояснения")


class CosmeticQueryResult(BaseSchema):
    """Ответ backend на запрос строк."""

    total: int = Field(default=..., description="Число подходящих строк")
    rows: list[CosmeticRow] = Field(default=..., description="Строки страницы")
    totals: list[Total] = Field(default_factory=list, description="Итоги по всем строкам фильтра, если запрошены")


class CosmeticPage(CosmeticQueryResult):
    """Страница строк для клиента MCP."""

    next_offset: int | None = Field(default=..., description="Смещение следующей страницы, null если строк больше нет")
