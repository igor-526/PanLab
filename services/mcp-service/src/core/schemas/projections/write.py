from uuid import UUID

from pydantic import Field

from core.schemas.baseschema import BaseSchema

from .cosmetics import Issue, Option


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


class Aggregate(BaseSchema):
    """Значение агрегата, общее для всех строк."""

    expression: str = Field(default=..., description="Запись агрегата")
    value: str | int | float | bool | None = Field(default=..., description="Значение или null")
    issue: Issue | None = Field(default=..., description="Причина пустоты или ошибки, null без пояснения")


class Dependency(BaseSchema):
    """Колонка, от которой зависит формула."""

    uuid: UUID = Field(default=..., description="UUID колонки")
    title: str = Field(default=..., description="Название колонки")
    formula: bool = Field(default=..., description="Колонка сама является формулой")


class FormulaValidation(BaseSchema):
    """Итог проверки формулы и до пяти строк превью."""

    valid: bool = Field(default=..., description="Формулу можно сохранить и ошибок вычисления нет")
    errors: list[str] = Field(default=..., description="Причины отказа или ошибки вычисления на русском языке")
    preview: list[PreviewRow] = Field(default=..., description="До пяти строк результата")
    aggregates: list[Aggregate] = Field(default_factory=list, description="Значения агрегатов по всей таблице")
    dependencies: list[Dependency] = Field(
        default_factory=list, description="Источники формулы, затем остальные формулы цепочки по порядку вычисления"
    )
    warnings: list[str] = Field(default_factory=list, description="Предупреждения о зависимых формулах")


class FormulaChange(BaseSchema):
    """Итог создания или изменения формулы."""

    saved: bool = Field(default=..., description="Формула сохранена")
    uuid: UUID | None = Field(default=None, description="UUID созданной колонки, null при изменении или отказе")
    errors: list[str] = Field(default=..., description="Причины отказа, при которых ничего не сохранено")
    warnings: list[str] = Field(default=..., description="Ошибки вычисления в строках при сохранённой формуле")
    preview: list[PreviewRow] = Field(default=..., description="До пяти строк результата")
    aggregates: list[Aggregate] = Field(default_factory=list, description="Значения агрегатов по всей таблице")
    dependencies: list[Dependency] = Field(
        default_factory=list, description="Источники формулы, затем остальные формулы цепочки по порядку вычисления"
    )
