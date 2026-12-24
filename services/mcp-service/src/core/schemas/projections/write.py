from uuid import UUID

from pydantic import Field

from core.schemas.baseschema import BaseSchema

from .cosmetics import Option


class Created(BaseSchema):
    """Идентификатор созданной строки или колонки."""

    uuid: UUID = Field(default=..., description="UUID созданного объекта")


class Done(BaseSchema):
    """Краткий результат операции без данных."""

    ok: bool = Field(default=..., description="Операция выполнена")


class OptionList(BaseSchema):
    """Варианты справочника после изменения."""

    options: list[Option] = Field(default=..., description="Варианты в порядке настроек с UUID")


class PreviewRow(BaseSchema):
    """Результат формулы по одной строке."""

    uuid: UUID = Field(default=..., description="UUID строки")
    name: str = Field(default=..., description="Наименование средства")
    value: str | int | float | bool | None = Field(default=..., description="Результат или null")


class FormulaValidation(BaseSchema):
    """Итог проверки формулы и до пяти строк превью."""

    valid: bool = Field(default=..., description="Формулу можно сохранить и ошибок вычисления нет")
    errors: list[str] = Field(default=..., description="Причины отказа или ошибки вычисления на русском языке")
    preview: list[PreviewRow] = Field(default=..., description="До пяти строк результата")


class FormulaChange(BaseSchema):
    """Итог создания или изменения формулы."""

    saved: bool = Field(default=..., description="Формула сохранена")
    uuid: UUID | None = Field(default=None, description="UUID созданной колонки, null при изменении или отказе")
    errors: list[str] = Field(default=..., description="Причины отказа, при которых ничего не сохранено")
    warnings: list[str] = Field(default=..., description="Ошибки вычисления в строках при сохранённой формуле")
    preview: list[PreviewRow] = Field(default=..., description="До пяти строк результата")
