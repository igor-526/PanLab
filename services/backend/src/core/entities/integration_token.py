from datetime import UTC, datetime
from uuid import UUID

from pydantic import Field

from .base import Entity


class IntegrationToken(Entity):
    """Хэш персонального токена интеграции пользователя. Открытое значение не хранится."""

    user_id: UUID = Field(default=..., description="Публичный идентификатор владельца токена")
    token_hash: str = Field(default=..., description="SHA-256 токена в hex, 64 символа")
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC), description="Момент первого выпуска токена (UTC)"
    )
    rotated_at: datetime | None = Field(
        default=None, description="Момент последнего перевыпуска (UTC); null, если токен не перевыпускался"
    )
