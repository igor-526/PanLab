from uuid import UUID

from core.entities import User
from core.exceptions import UnauthorizedError
from core.protocols.repositories import UserRepositoryProtocol
from core.protocols.utils import TokenProtocol


class SessionService:
    def __init__(self, users: UserRepositoryProtocol, tokens: TokenProtocol) -> None:
        self._users = users
        self._tokens = tokens

    async def current(self, user_id: UUID, version: int, *, lock: bool = False) -> tuple[User, UUID]:
        account = await self._users.by_uuid(user_id, lock=lock)
        if account is None or not account[0].is_active or account[0].token_version != version:
            raise UnauthorizedError("Пользователь не авторизован")
        return account

    async def refresh(self, user_id: UUID, version: int) -> None:
        user, _ = await self.current(user_id, version)
        self._tokens.issue(user.id, user.token_version)
