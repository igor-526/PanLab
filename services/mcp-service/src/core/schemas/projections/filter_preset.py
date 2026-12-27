from uuid import UUID

from pydantic import Field

from core.schemas.api import FilterPresetCreate
from core.schemas.baseschema import BaseSchema


class FilterPresetSummary(BaseSchema):
    """Запись в списке пресетов воркспейса."""

    uuid: UUID = Field(default=..., description="Идентификатор пресета")
    name: str = Field(default=..., description="Название пресета")


class FilterPreset(FilterPresetCreate):
    """Сохранённые настройки выборки и имя пресета."""

    uuid: UUID = Field(default=..., description="Идентификатор пресета")


class FilterPresetList(BaseSchema):
    """Пресеты текущего воркспейса."""

    presets: list[FilterPresetSummary] = Field(default=..., description="Имена и UUID доступных пресетов")
