from core.entities import User
from core.exceptions import ClientError, UnauthorizedError
from core.protocols.repositories import UserRepositoryProtocol
from core.protocols.utils import PasswordProtocol, TokenProtocol
from core.schemas.api import Login, PasswordChange, Profile

from .profile_service import ProfileService


class AuthService:
    def __init__(self, users: UserRepositoryProtocol, passwords: PasswordProtocol, tokens: TokenProtocol) -> None:
        self._users = users
        self._passwords = passwords
        self._tokens = tokens

    async def login(self, data: Login) -> Profile:
        account = await self._users.by_email(ProfileService.email(data.email))
        message = "Неверная электронная почта или пароль"
        if account is None:
            # Не раскрываем по времени ответа отсутствие адреса в базе.
            await self._passwords.hash(data.password)
            raise UnauthorizedError(message)
        user, workspace_uuid = account
        if not await self._passwords.verify(data.password, user.password_hash) or not user.is_active:
            raise UnauthorizedError(message)
        self._tokens.issue(user.id, user.token_version)
        return ProfileService.view(user, workspace_uuid)

    async def change_password(self, user: User, data: PasswordChange) -> None:
        if not await self._passwords.verify(data.current_password, user.password_hash):
            raise UnauthorizedError("Неверный текущий пароль")
        if data.current_password == data.new_password:
            raise ClientError("Новый пароль должен отличаться от текущего")
        user.password_hash = await self._passwords.hash(data.new_password)
        user.token_version += 1
        await self._users.update_password(user)
        self._tokens.issue(user.id, user.token_version)
