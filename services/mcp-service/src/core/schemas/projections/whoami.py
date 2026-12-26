from datetime import datetime
from uuid import UUID

from pydantic import Field

from core.schemas.baseschema import BaseSchema


class Whoami(BaseSchema):
    """Данные владельца токена, полученные из интеграционного API backend."""

    uuid: UUID = Field(default=..., description="Публичный идентификатор пользователя")
    email: str = Field(default=..., description="Электронная почта для входа")
    first_name: str = Field(default=..., description="Имя пользователя")
    last_name: str = Field(default=..., description="Фамилия пользователя")
    middle_name: str | None = Field(default=..., description="Отчество, null при отсутствии")
    workspace_uuid: UUID = Field(default=..., description="Идентификатор основного пространства пользователя")
    created_at: datetime = Field(default=..., description="Время регистрации в UTC")
