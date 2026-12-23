import math
import re
from datetime import date, datetime, time
from enum import StrEnum

from pydantic import Field, field_validator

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
