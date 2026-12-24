from uuid import UUID

from pydantic import Field, field_validator

from core.exceptions import ClientError

from .base import Entity

type CellValue = str | int | float | bool | list[str] | None


class Cosmetic(Entity):
    """Средство и заполненные атрибуты по постоянным идентификаторам колонок."""

    name: str = Field(default=..., description="Название средства от 1 до 255 символов")
    values: dict[UUID, CellValue] = Field(default_factory=dict, description="Значения атрибутов, время в UTC")

    @field_validator("name")
    @classmethod
    def validate_name(cls, name: str) -> str:
        name = name.strip()
        if not 1 <= len(name) <= 255 or "\x00" in name:
            raise ClientError("Укажите наименование от 1 до 255 символов без нулевых символов")
        return name
