from pydantic import Field, SecretStr

from .base import Entity, TimeStampMixin


class User(Entity, TimeStampMixin):
    """Внутренние данные учётной записи для проверки входа и управления профилем."""

    email: str = Field(default=..., description="Нормализованный адрес для входа")
    first_name: str = Field(default=..., description="Имя владельца учётной записи")
    last_name: str = Field(default=..., description="Фамилия владельца учётной записи")
    middle_name: str | None = Field(default=..., description="Отчество владельца, null при отсутствии")
    password_hash: SecretStr = Field(default=..., description="Хеш пароля с солью для проверки входа")
    is_active: bool = Field(default=True, description="Владельцу разрешён вход")
    token_version: int = Field(default=1, description="Версия пароля для отзыва ранее выданных токенов")
