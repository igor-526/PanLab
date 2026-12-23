from pydantic import Field

from core.schemas.baseschema import BaseSchema


class ErrorResponse(BaseSchema):
    """Безопасное сообщение для уведомления пользователя."""

    detail: str = Field(default=..., description="Причина ошибки на русском языке")
