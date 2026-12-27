from typing import Annotated
from uuid import UUID

from pydantic import ConfigDict, Field, StringConstraints

from core.schemas.baseschema import BaseSchema

from .table_query import TableSelection


class FilterPresetName(BaseSchema):
    """Имя пресета при создании и переименовании."""

    model_config = ConfigDict(extra="forbid")
    name: Annotated[str, StringConstraints(strip_whitespace=True)] = Field(
        default=..., min_length=1, max_length=63, description="Уникальное в воркспейсе имя без пробелов по краям"
    )


class FilterPresetInfo(FilterPresetName):
    """Запись в списке пресетов воркспейса."""

    uuid: UUID = Field(default=..., description="Идентификатор пресета")


class FilterPresetCreate(FilterPresetName, TableSelection):
    """Имя и снимок настроек таблицы для нового пресета."""

    column_uuids: list[UUID] | None = Field(
        default=None, description="UUID видимых колонок по порядку. Пустой список или null означает все колонки"
    )


class FilterPresetDetail(FilterPresetCreate):
    """Сохранённое имя и снимок настроек таблицы."""

    uuid: UUID = Field(default=..., description="Идентификатор пресета")
