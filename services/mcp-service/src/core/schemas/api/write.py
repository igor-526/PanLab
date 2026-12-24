from uuid import UUID

from pydantic import ConfigDict, Field

from core.entities import ColumnType
from core.schemas.baseschema import BaseSchema

type CellInput = str | int | float | bool | list[str] | None


class OptionInput(BaseSchema):
    """Вариант справочника: существующий с UUID или новый без него."""

    model_config = ConfigDict(extra="forbid")
    label: str = Field(default=..., description="Название варианта")
    uuid: UUID | None = Field(default=None, description="UUID существующего варианта, null для нового")


class RowName(BaseSchema):
    """Тело создания и переименования средства."""

    model_config = ConfigDict(extra="forbid")
    name: str = Field(default=..., description="Наименование средства")


class CellWrite(BaseSchema):
    """Тело записи значения ячейки."""

    model_config = ConfigDict(extra="forbid")
    value: CellInput = Field(default=..., description="Новое значение по типу колонки, null очищает ячейку")


class ColumnCreate(BaseSchema):
    """Тело создания обычной колонки."""

    model_config = ConfigDict(extra="forbid")
    title: str = Field(default=..., description="Название колонки")
    type: ColumnType = Field(default=..., description="Тип значения колонки")
    editable: bool = Field(default=True, description="Значения можно редактировать")
    multiple: bool | None = Field(default=None, description="Множественный выбор, только для справочника")
    options: list[OptionInput] | None = Field(default=None, description="Варианты справочника, null вне справочника")
    fill: str | None = Field(default=None, description="Цвет фона #RRGGBB")
    hint: str = Field(default="", description="Подсказка заголовка")


class ColumnChanges(BaseSchema):
    """Частичное изменение колонки, в запрос попадают только заданные поля."""

    model_config = ConfigDict(extra="forbid")
    title: str | None = Field(default=None, description="Новое название")
    editable: bool | None = Field(default=None, description="Значения можно редактировать")
    multiple: bool | None = Field(default=None, description="Множественный выбор справочника")
    fill: str | None = Field(default=None, description="Цвет фона #RRGGBB, явный null снимает заливку")
    hint: str | None = Field(default=None, description="Подсказка заголовка")


class OptionsBody(BaseSchema):
    """Тело замены списка вариантов справочника."""

    model_config = ConfigDict(extra="forbid")
    options: list[OptionInput] = Field(default=..., description="Полный список вариантов в новом порядке")


class ColumnOrderBody(BaseSchema):
    """Тело изменения порядка колонок."""

    model_config = ConfigDict(extra="forbid")
    uuids: list[UUID] = Field(default=..., description="Все дополнительные колонки в новом порядке")


class PinBody(BaseSchema):
    """Тело закрепления колонки."""

    model_config = ConfigDict(extra="forbid")
    pinned: bool = Field(default=..., description="Закрепить колонку при прокрутке")


class FormulaCheckBody(BaseSchema):
    """Тело проверки формулы."""

    model_config = ConfigDict(extra="forbid")
    expression: str = Field(default=..., description="Текст формулы")
    type: ColumnType = Field(default=..., description="Тип результата")
    column: UUID | None = Field(default=None, description="UUID формульной колонки при проверке нового правила")


class FormulaColumnBody(BaseSchema):
    """Тело создания формульной колонки."""

    model_config = ConfigDict(extra="forbid")
    title: str = Field(default=..., description="Название колонки")
    type: ColumnType = Field(default=..., description="Тип результата")
    expression: str = Field(default=..., description="Текст формулы")


class FormulaUpdateBody(BaseSchema):
    """Тело изменения формулы существующей колонки."""

    model_config = ConfigDict(extra="forbid")
    expression: str = Field(default=..., description="Новый текст формулы")
    revision: int = Field(default=..., description="Текущая ревизия правила")
