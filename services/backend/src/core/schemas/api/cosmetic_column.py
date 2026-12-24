from typing import Literal
from uuid import UUID

from pydantic import ConfigDict, Field, StrictBool, StrictInt

from core.entities import ColumnType
from core.schemas.baseschema import BaseSchema


class ColumnStyle(BaseSchema):
    """Независимые параметры текста заголовка или значений."""

    model_config = ConfigDict(extra="forbid")
    hint: str = Field(default=..., description="Подсказка при наведении, пустая строка без подсказки")
    align: Literal["left", "center", "right"] = Field(default=..., description="Горизонтальное выравнивание текста")
    bold: StrictBool = Field(default=..., description="Жирное начертание")
    italic: StrictBool = Field(default=..., description="Курсивное начертание")
    underline: StrictBool = Field(default=..., description="Подчёркивание текста")


class ColumnAppearance(BaseSchema):
    """Название, тип, оформление и доступность редактирования колонки."""

    model_config = ConfigDict(extra="forbid")
    title: str = Field(default=..., description="Отображаемое название колонки")
    type: ColumnType = Field(default=..., description="Тип значения, после создания не меняется")
    editable: StrictBool = Field(default=..., description="Значения можно редактировать")
    header: ColumnStyle = Field(default=..., description="Оформление заголовка")
    cell: ColumnStyle = Field(default=..., description="Оформление значений")
    fill: str | None = Field(default=..., description="Цвет фона ячеек #RRGGBB или null без заливки")
    multiple: StrictBool | None = Field(default=None, description="Разрешён множественный выбор, null вне справочника")


class DictionaryOptionInput(BaseSchema):
    """Название и идентификатор варианта при изменении справочника."""

    model_config = ConfigDict(extra="forbid")
    label: str = Field(default=..., description="Отображаемое название варианта")
    uuid: UUID | None = Field(default=None, description="UUID существующего варианта, null для нового варианта")


class DictionaryOptionOutput(BaseSchema):
    """Название и постоянный идентификатор варианта справочника."""

    label: str = Field(default=..., description="Отображаемое название варианта")
    uuid: UUID = Field(default=..., description="Постоянный идентификатор варианта")


class FormulaDraft(BaseSchema):
    """Черновик с метаданными открытого редактора."""

    model_config = ConfigDict(extra="forbid")
    expression: str = Field(default=..., description="Текст выражения на языке формул PanLab")
    context: str = Field(default=..., description="Непрозрачный отпечаток источников из ответа таблицы")
    revision: StrictInt | None = Field(
        default=None, description="Ожидаемая ревизия сохранённого правила, null при создании"
    )


class FormulaOutput(BaseSchema):
    """Правило для просмотра и редактирования вместе с его версией."""

    expression: str = Field(default=..., description="Текст выражения с актуальными названиями или UUID источников")
    revision: int = Field(default=..., description="Текущая положительная ревизия, начиная с 1")


class ColumnSettings(ColumnAppearance):
    """Настройки пользовательского атрибута при создании и изменении."""

    options: list[DictionaryOptionInput] | None = Field(
        default=None, description="Полный список вариантов в новом порядке, null вне справочника"
    )
    formula: FormulaDraft | None = Field(default=None, description="Правило и версия черновика, null при ручном вводе")


class ColumnOrder(BaseSchema):
    """Порядок дополнительных колонок."""

    model_config = ConfigDict(extra="forbid")
    uuids: list[UUID] = Field(default=..., description="Все дополнительные колонки в новом порядке без повторов")


class ColumnPin(BaseSchema):
    """Изменение закрепления одной колонки."""

    model_config = ConfigDict(extra="forbid")
    pinned: StrictBool = Field(default=..., description="Оставлять колонку видимой при прокрутке")


class ColumnKey(BaseSchema):
    """Предварительный ключ, который будет перепроверен при сохранении."""

    key: str = Field(default=..., description="Ключ для сопоставления ячейки со значением в строке")
