from pydantic import ConfigDict, Field

from core.schemas.baseschema import BaseSchema

from .table_query import TableSelection


class FilterPresetName(BaseSchema):
    """Имя при создании и переименовании пресета."""

    model_config = ConfigDict(extra="forbid")
    name: str = Field(default=..., description="Уникальное в воркспейсе имя, от 1 до 63 символов без крайних пробелов")


class FilterPresetCreate(FilterPresetName, TableSelection):
    """Имя и снимок настроек таблицы без поиска и пагинации."""
