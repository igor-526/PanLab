from uuid import UUID

from pydantic import Field

from .base import Entity, TimeStampMixin


class Workspace(Entity, TimeStampMixin):
    """Личное рабочее пространство одного владельца."""

    user_uuid: UUID = Field(default=..., description="Идентификатор аккаунта владельца")
    name: str = Field(default="Личное", description="Название пространства в переключателе")
    is_primary: bool = Field(default=False, description="Пространство используется по умолчанию")
