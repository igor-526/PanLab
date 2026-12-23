from pydantic import Field

from .base import Entity, TimeStampMixin


class Workspace(Entity, TimeStampMixin):
    """Личное рабочее пространство одного владельца."""

    user_id: int = Field(default=..., description="Внутренний ключ владельца пространства")
