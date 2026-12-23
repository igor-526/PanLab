from datetime import datetime
from uuid import UUID

from pydantic import ConfigDict, Field, SecretStr

from core.schemas.baseschema import BaseSchema


class Profile(BaseSchema):
    """Общие публичные данные текущего пользователя."""

    uuid: UUID = Field(default=..., description="Публичный идентификатор владельца")
    email: str = Field(default=..., description="Электронная почта для входа")
    first_name: str = Field(default=..., description="Имя владельца учётной записи")
    last_name: str = Field(default=..., description="Фамилия владельца учётной записи")
    middle_name: str | None = Field(default=..., description="Отчество владельца, null при отсутствии")
    workspace_uuid: UUID = Field(default=..., description="Публичный идентификатор личного пространства")
    created_at: datetime = Field(default=..., description="Время регистрации в UTC")


class ProfileUpdate(BaseSchema):
    """Изменения данных владельца без передачи идентификаторов."""

    model_config = ConfigDict(extra="forbid")
    email: str | None = Field(
        default=None, description="Новый адрес для входа. Пропуск сохраняет прежний, null запрещён"
    )
    first_name: str | None = Field(default=None, description="Новое имя. Пропуск сохраняет прежнее, null запрещён")
    last_name: str | None = Field(default=None, description="Новая фамилия. Пропуск сохраняет прежнюю, null запрещён")
    middle_name: str | None = Field(default=None, description="Новое отчество. Пропуск сохраняет, null очищает")
    current_password: SecretStr | None = Field(
        default=None,
        max_length=128,
        description="Пароль для смены почты. В остальных случаях можно пропустить или передать null",
    )
