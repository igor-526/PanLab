from uuid import UUID

from pydantic import ConfigDict, Field, StrictBool, StrictInt

from core.entities import CellValue, ColumnType
from core.schemas.baseschema import BaseSchema

from .cosmetic_column import DictionaryOptionInput, DictionaryOptionOutput
from .cosmetic_table import FormulaAggregate, FormulaDependency, FormulaPreviewRow


class IntegrationCreated(BaseSchema):
    """Идентификатор созданной строки или колонки."""

    uuid: UUID = Field(default=..., description="UUID созданного объекта")


class IntegrationCellInput(BaseSchema):
    """Новое значение ячейки по типу колонки."""

    model_config = ConfigDict(extra="forbid")
    value: CellValue = Field(
        default=...,
        description="Значение по типу колонки, справочник — список UUID вариантов, null очищает ячейку",
    )


class IntegrationColumnCreate(BaseSchema):
    """Настройки новой ручной колонки в сжатом виде для LLM-клиента."""

    model_config = ConfigDict(extra="forbid")
    title: str = Field(default=..., description="Название колонки")
    type: ColumnType = Field(default=..., description="Тип значения, после создания не меняется")
    editable: StrictBool = Field(default=True, description="Значения можно редактировать")
    multiple: StrictBool | None = Field(default=None, description="Множественный выбор, только для справочника")
    options: list[DictionaryOptionInput] | None = Field(
        default=None, description="Варианты нового справочника без UUID, null вне справочника"
    )
    fill: str | None = Field(default=None, description="Цвет фона ячеек #RRGGBB или null без заливки")
    hint: str = Field(default="", description="Подсказка заголовка, пустая строка без подсказки")


class IntegrationColumnUpdate(BaseSchema):
    """Изменяемые настройки колонки, незаданные поля остаются прежними."""

    model_config = ConfigDict(extra="forbid")
    title: str | None = Field(default=None, description="Новое название колонки")
    editable: StrictBool | None = Field(default=None, description="Значения можно редактировать")
    multiple: StrictBool | None = Field(default=None, description="Множественный выбор справочника")
    fill: str | None = Field(default=None, description="Цвет фона #RRGGBB, явный null снимает заливку")
    hint: str | None = Field(default=None, description="Подсказка заголовка")


class IntegrationOptions(BaseSchema):
    """Полный список вариантов справочника в новом порядке."""

    model_config = ConfigDict(extra="forbid")
    options: list[DictionaryOptionInput] = Field(
        default=..., description="Существующие варианты с UUID и новые без UUID, пропущенные варианты удаляются"
    )


class IntegrationOptionList(BaseSchema):
    """Актуальные варианты справочника после изменения."""

    options: list[DictionaryOptionOutput] = Field(default=..., description="Варианты в порядке настроек с UUID")


class IntegrationFormulaCheck(BaseSchema):
    """Черновик формулы на проверку без сохранения."""

    model_config = ConfigDict(extra="forbid")
    expression: str = Field(default=..., description="Текст выражения на языке формул PanLab")
    type: ColumnType = Field(default=..., description="Скалярный тип результата")
    column: UUID | None = Field(default=None, description="UUID формульной колонки при проверке новой версии правила")


class IntegrationFormulaValidation(BaseSchema):
    """Итог проверки формулы и до пяти примеров расчёта."""

    valid: bool = Field(default=..., description="Формулу можно сохранить и ошибок вычисления в примерах нет")
    errors: list[str] = Field(default=..., description="Причины отказа на русском языке, пусто при valid")
    preview: list[FormulaPreviewRow] = Field(default=..., description="До пяти строк результата, пусто при ошибке")
    aggregates: list[FormulaAggregate] = Field(
        default_factory=list, description="Значения агрегатов формулы по всей таблице"
    )
    dependencies: list[FormulaDependency] = Field(
        default_factory=list, description="Источники формулы, затем остальные формулы цепочки по порядку вычисления"
    )
    warnings: list[str] = Field(default_factory=list, description="Предупреждения о зависимых формулах")


class IntegrationFormulaColumn(BaseSchema):
    """Новая формульная колонка."""

    model_config = ConfigDict(extra="forbid")
    title: str = Field(default=..., description="Название колонки")
    type: ColumnType = Field(default=..., description="Скалярный тип результата")
    expression: str = Field(default=..., description="Текст выражения на языке формул PanLab")
    fill: str | None = Field(default=None, description="Цвет фона ячеек #RRGGBB или null без заливки")
    hint: str = Field(default="", description="Подсказка заголовка, пустая строка без подсказки")


class IntegrationFormulaUpdate(BaseSchema):
    """Новое выражение существующей формульной колонки."""

    model_config = ConfigDict(extra="forbid")
    expression: str = Field(default=..., description="Новый текст выражения")
    revision: StrictInt = Field(default=..., description="Текущая ревизия правила из схемы таблицы")
