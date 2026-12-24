from datetime import UTC, datetime
from uuid import UUID

from core.entities import IntegrationToken, User
from core.exceptions import UnauthorizedError
from core.protocols.repositories import IntegrationTokenRepositoryProtocol, UserRepositoryProtocol
from core.protocols.utils import IntegrationTokenCodecProtocol
from core.schemas.api import IntegrationTokenIssued, IntegrationTokenStatus


class IntegrationTokenService:
    def __init__(
        self,
        tokens: IntegrationTokenRepositoryProtocol,
        users: UserRepositoryProtocol,
        codec: IntegrationTokenCodecProtocol,
    ) -> None:
        self._tokens = tokens
        self._users = users
        self._codec = codec

    async def status(self, user: User) -> IntegrationTokenStatus:
        token = await self._tokens.by_user(user.id)
        if token is None:
            return IntegrationTokenStatus(exists=False, created_at=None, rotated_at=None)
        return IntegrationTokenStatus(exists=True, created_at=token.created_at, rotated_at=token.rotated_at)

    async def issue(self, user: User) -> IntegrationTokenIssued:
        # Вызывается под блокировкой строки пользователя, поэтому параллельные выпуски идут по очереди.
        raw = self._codec.generate()
        digest = self._codec.digest(raw)
        token = await self._tokens.by_user(user.id)
        if token is None:
            token = IntegrationToken(user_id=user.id, token_hash=digest)
            await self._tokens.create(token)
        else:
            token.token_hash = digest
            token.rotated_at = datetime.now(UTC)
            await self._tokens.rotate(token)
        return IntegrationTokenIssued(token=raw, created_at=token.created_at, rotated_at=token.rotated_at)

    async def revoke(self, user: User) -> None:
        await self._tokens.delete(user.id)

    async def authenticate(self, raw: str | None, *, lock: bool = False) -> tuple[User, UUID]:
        token = await self._tokens.by_hash(self._codec.digest(raw)) if raw else None
        account = await self._users.by_uuid(token.user_id, lock=lock) if token else None
        if account is None or not account[0].is_active:
            raise UnauthorizedError("Токен интеграции недействителен")
        return account
