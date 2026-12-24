from uuid import UUID

from pydantic import Field

from core.entities import CellValue
from core.schemas.baseschema import BaseSchema

from .cosmetic_column import ColumnAppearance, DictionaryOptionOutput


class TableColumn(ColumnAppearance):
    """Настройки и возможности колонки таблицы."""

    uuid: UUID = Field(default=..., description="Постоянный UUID колонки, нулевой у наименования")
    key: str = Field(default=..., description="Актуальный ключ в значениях и адресах строки")
    pinned: bool = Field(default=..., description="Колонка закреплена при прокрутке")
    movable: bool = Field(default=..., description="Порядок колонки можно изменить")
    configurable: bool = Field(default=..., description="Пользователю доступны настройки колонки")
    filterable: bool = Field(default=False, description="Доступна фильтрация по колонке")
    sortable: bool = Field(default=False, description="Доступна сортировка по колонке")
    options: list[DictionaryOptionOutput] | None = Field(
        default=None, description="Варианты в порядке настроек, null вне справочника"
    )


class TableRow(BaseSchema):
    """Значения строки и действия над отдельными ячейками."""

    uuid: UUID = Field(default=..., description="Идентификатор строки")
    values: dict[str, CellValue] = Field(
        default=...,
        description="Значения по ключам колонок, UUID в справочниках, время в UTC, null если не задано",
    )
    endpoints: dict[str, str] = Field(default=..., description="Адреса POST для редактируемых ячеек по ключам колонок")


class CosmeticTable(BaseSchema):
    """Описание колонок и данные личной таблицы средств."""

    columns: list[TableColumn] = Field(default=..., description="Колонки в порядке отображения")
    rows: list[TableRow] = Field(default=..., description="Строки личного пространства")
