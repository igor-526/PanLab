from pydantic import Field

from core.schemas.baseschema import BaseSchema


class WorkspaceName(BaseSchema):
    """Тело запроса создания или переименования пространства."""

    name: str = Field(default=..., description="Название пространства")
