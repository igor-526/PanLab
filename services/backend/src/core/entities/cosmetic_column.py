import math
import re
from datetime import date, datetime, time
from enum import StrEnum
from typing import Self
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator

from core.exceptions import ClientError

from .base import Entity
from .cosmetic import CellValue


class ColumnType(StrEnum):
    TEXT = "text"
    INTEGER = "integer"
    DECIMAL = "decimal"
    DATE = "date"
    TIME = "time"
    DATETIME = "datetime"
    BOOLEAN = "boolean"
    DICTIONARY = "dictionary"


class DictionaryOption(BaseModel):
    """Вариант справочника, сохраняющий идентификатор при переименовании."""

    uuid: UUID = Field(default=..., description="Постоянный идентификатор варианта внутри колонки")
    label: str = Field(default=..., description="Отображаемое название варианта без крайних пробелов")

    @field_validator("label")
    @classmethod
    def validate_label(cls, label: str) -> str:
        label = label.strip()
        if not label or "\x00" in label or label.casefold() == "не выбрано":
            raise ClientError("Введите непустое название варианта, отличное от «Не выбрано» и без нулевых символов")
        return label


class CosmeticColumn(Entity):
    """Описание пользовательского атрибута и его положения в таблице средств."""

    title: str = Field(default=..., description="Название дополнительной колонки")
    type: ColumnType = Field(default=..., description="Неизменяемый тип значений")
    key: str = Field(default=..., description="Текущий уникальный ключ атрибута в таблице")
    position: int = Field(default=..., description="Порядковый номер среди дополнительных колонок с нуля")
    pinned: bool = Field(default=False, description="Колонка остаётся видимой при прокрутке")
    editable: bool = Field(default=..., description="Пользователь может изменять значения")
    header: dict[str, str | bool] = Field(default=..., description="Оформление и подсказка заголовка")
    cell: dict[str, str | bool] = Field(default=..., description="Оформление и подсказка ячеек")
    fill: str | None = Field(default=..., description="Цвет фона ячеек #RRGGBB или null без заливки")
    multiple: bool | None = Field(default=None, description="Разрешён множественный выбор, null вне справочника")
    options: list[DictionaryOption] | None = Field(
        default=None, description="Варианты в заданном порядке, null вне справочника"
    )
    formula_expression: str | None = Field(
        default=None, description="Каноническое выражение со ссылками по UUID, null при ручном заполнении"
    )
    formula_revision: int | None = Field(
        default=None, description="Положительная версия сохранённого правила, null при ручном заполнении"
    )

    @model_validator(mode="after")
    def validate_formula(self) -> Self:
        if self.formula_expression is None:
            if self.formula_revision is not None:
                raise ClientError("Ревизия доступна только для формульной колонки")
        elif self.editable or self.type == ColumnType.DICTIONARY:
            raise ClientError("Формула требует скалярного результата и ячеек только для чтения")
        elif self.formula_revision is None or self.formula_revision < 1:
            raise ClientError("Неверная ревизия формулы")
        return self

    @model_validator(mode="after")
    def validate_dictionary(self) -> Self:
        if self.type != ColumnType.DICTIONARY:
            if self.multiple is not None or self.options is not None:
                raise ClientError("Варианты и режим выбора доступны только для справочника")
            return self
        if self.multiple is None or self.options is None:
            raise ClientError("Укажите режим выбора и список вариантов справочника")
        if len({option.uuid for option in self.options}) != len(self.options):
            raise ClientError("Идентификаторы вариантов справочника не должны повторяться")
        if len({option.label.casefold() for option in self.options}) != len(self.options):
            raise ClientError("Названия вариантов справочника не должны повторяться")
        return self

    @field_validator("fill")
    @classmethod
    def validate_fill(cls, color: str | None) -> str | None:
        if color is not None and not re.fullmatch("#[0-9a-fA-F]{6}", color):
            raise ClientError("Укажите цвет заливки в формате #RRGGBB")
        return color

    @staticmethod
    def validate_title(title: str) -> str:
        title = title.strip()
        if not title or "\x00" in title:
            raise ClientError("Введите название колонки без нулевых символов")
        return title

    def validate_value(self, value: CellValue) -> CellValue:
        if value is None:
            return value
        if self.type == ColumnType.DICTIONARY:
            return self._dictionary_value(value)
        if self.type == ColumnType.BOOLEAN and isinstance(value, bool):
            return value
        if self.type == ColumnType.INTEGER and type(value) is int:
            if abs(value) >= 2**53:
                raise ClientError("Укажите целое число от −9007199254740991 до 9007199254740991")
            return value
        if self.type == ColumnType.DECIMAL and isinstance(value, int | float) and not isinstance(value, bool):
            try:
                number = float(value)
            except OverflowError as exc:
                raise ClientError("Число выходит за пределы допустимого диапазона") from exc
            if math.isfinite(number):
                return number
        if isinstance(value, str):
            if self.type == ColumnType.TEXT:
                return value
            try:
                if self.type == ColumnType.DATE and date.fromisoformat(value).isoformat() == value:
                    return value
                if (
                    self.type == ColumnType.TIME
                    and len(value) == 5
                    and time.fromisoformat(value).isoformat(timespec="minutes") == value
                ):
                    return value
                if self.type == ColumnType.DATETIME and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:00Z", value):
                    datetime.fromisoformat(value)
                    return value
            except ValueError:
                pass
        raise ClientError("Значение не соответствует типу колонки")

    def _dictionary_value(self, value: CellValue) -> list[str]:
        if not isinstance(value, list) or not value:
            raise ClientError("Укажите выбранные варианты справочника или очистите ячейку")
        if not self.multiple and len(value) > 1:
            raise ClientError("В этой колонке можно выбрать только один вариант")
        try:
            chosen = {UUID(key) for key in value}
        except ValueError as exc:
            raise ClientError("Укажите идентификаторы вариантов справочника в формате UUID") from exc
        if len(chosen) != len(value):
            raise ClientError("Выбранные варианты не должны повторяться")
        ordered = [str(option.uuid) for option in self.options or [] if option.uuid in chosen]
        if len(ordered) != len(chosen):
            raise ClientError("Вариант недоступен. Обновите таблицу")
        return ordered
