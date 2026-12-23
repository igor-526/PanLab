from pydantic import ConfigDict, Field, SecretStr

from core.schemas.baseschema import BaseSchema


class AuthSettings(BaseSchema):
    """Доступность самостоятельной регистрации."""

    registration_enabled: bool = Field(default=..., description="Разрешено создавать новые учётные записи")


class Login(BaseSchema):
    """Учётные данные для входа по электронной почте."""

    model_config = ConfigDict(extra="forbid")
    email: str = Field(default=..., description="Электронная почта для входа")
    password: SecretStr = Field(default=..., max_length=128, description="Пароль владельца")


class Registration(BaseSchema):
    """Данные для создания учётной записи и личного пространства."""

    model_config = ConfigDict(extra="forbid")
    email: str = Field(default=..., description="Электронная почта для входа")
    password: SecretStr = Field(default=..., min_length=8, max_length=128, description="Новый пароль владельца")
    first_name: str = Field(default=..., description="Имя владельца учётной записи")
    last_name: str = Field(default=..., description="Фамилия владельца учётной записи")
    middle_name: str | None = Field(default=None, description="Отчество владельца, null при отсутствии")


class PasswordChange(BaseSchema):
    """Подтверждение текущего пароля и его замена."""

    model_config = ConfigDict(extra="forbid")
    current_password: SecretStr = Field(default=..., max_length=128, description="Действующий пароль для проверки")
    new_password: SecretStr = Field(
        default=..., min_length=8, max_length=128, description="Пароль для следующих входов"
    )
