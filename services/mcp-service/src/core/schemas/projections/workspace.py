from uuid import UUID

from pydantic import Field

from core.schemas.baseschema import BaseSchema


class Workspace(BaseSchema):
    """Описание личного пространства владельца токена."""

    uuid: UUID = Field(default=..., description="Идентификатор пространства")
    name: str = Field(default=..., description="Название пространства")
    is_primary: bool = Field(default=..., description="Используется ли пространство по умолчанию")


class WorkspaceList(BaseSchema):
    """Личные пространства владельца токена."""

    workspaces: list[Workspace] = Field(default=..., description="Все пространства владельца токена")
