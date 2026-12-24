from datetime import UTC
from uuid import UUID

from sqlalchemy import delete, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from core.entities import IntegrationToken
from models import integration_tokens


class IntegrationTokenRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def _one(self, condition) -> IntegrationToken | None:
        row = (await self._session.execute(select(integration_tokens).where(condition))).mappings().one_or_none()
        if row is None:
            return None
        created_at, rotated_at = row["created_at"], row["rotated_at"]
        # SQLite в тестах возвращает наивное время, PostgreSQL — с поясом.
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=UTC)
        if rotated_at is not None and rotated_at.tzinfo is None:
            rotated_at = rotated_at.replace(tzinfo=UTC)
        return IntegrationToken(
            id=row["uuid"],
            user_id=row["user_uuid"],
            token_hash=row["token_hash"],
            created_at=created_at,
            rotated_at=rotated_at,
        )

    async def by_user(self, user_id: UUID) -> IntegrationToken | None:
        return await self._one(integration_tokens.c.user_uuid == user_id)

    async def by_hash(self, token_hash: str) -> IntegrationToken | None:
        return await self._one(integration_tokens.c.token_hash == token_hash)

    async def create(self, token: IntegrationToken) -> None:
        await self._session.execute(
            insert(integration_tokens).values(
                uuid=token.id,
                user_uuid=token.user_id,
                token_hash=token.token_hash,
                created_at=token.created_at,
                rotated_at=token.rotated_at,
            )
        )

    async def rotate(self, token: IntegrationToken) -> None:
        await self._session.execute(
            update(integration_tokens)
            .where(integration_tokens.c.user_uuid == token.user_id)
            .values(token_hash=token.token_hash, rotated_at=token.rotated_at)
        )

    async def delete(self, user_id: UUID) -> None:
        await self._session.execute(delete(integration_tokens).where(integration_tokens.c.user_uuid == user_id))
