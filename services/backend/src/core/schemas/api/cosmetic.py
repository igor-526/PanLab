from pydantic import ConfigDict, Field

from core.schemas.baseschema import BaseSchema


class CosmeticName(BaseSchema):
    """Данные для создания или переименования средства."""

    model_config = ConfigDict(extra="forbid")
    name: str = Field(default=..., description="Наименование средства от 1 до 255 символов без крайних пробелов")
