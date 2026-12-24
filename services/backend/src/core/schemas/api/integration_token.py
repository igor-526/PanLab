from datetime import datetime

from pydantic import Field

from core.schemas.baseschema import BaseSchema


class IntegrationTokenStatus(BaseSchema):
    """Состояние токена интеграции без его значения."""

    exists: bool = Field(default=..., description="У пользователя есть действующий токен")
    created_at: datetime | None = Field(default=..., description="Первый выпуск в UTC; null без токена")
    rotated_at: datetime | None = Field(default=..., description="Последний перевыпуск в UTC; null, если не было")


class IntegrationTokenIssued(BaseSchema):
    """Выпущенный токен. Открытое значение показывается только в этом ответе."""

    token: str = Field(default=..., description="Токен интеграции вида pl_..., повторно получить нельзя")
    created_at: datetime = Field(default=..., description="Первый выпуск в UTC")
    rotated_at: datetime | None = Field(default=..., description="Последний перевыпуск в UTC; null при первом выпуске")
