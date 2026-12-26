from core.entities import User, Workspace
from core.exceptions import ClientError
from core.protocols.repositories import UserRepositoryProtocol, WorkspaceRepositoryProtocol
from core.protocols.utils import PasswordProtocol, TokenProtocol
from core.schemas.api import AuthSettings, Profile, Registration

from .profile_service import ProfileService


class RegistrationService:
    def __init__(
        self,
        users: UserRepositoryProtocol,
        workspaces: WorkspaceRepositoryProtocol,
        passwords: PasswordProtocol,
        tokens: TokenProtocol,
    ) -> None:
        self._users = users
        self._workspaces = workspaces
        self._passwords = passwords
        self._tokens = tokens

    @staticmethod
    def settings(enabled: bool) -> AuthSettings:
        return AuthSettings(registration_enabled=enabled)

    @staticmethod
    def ensure_enabled(enabled: bool) -> None:
        if not enabled:
            raise ClientError("Регистрация новых пользователей отключена")

    async def register(self, data: Registration) -> Profile:
        user = User(
            email=ProfileService.email(data.email),
            first_name=ProfileService.name(data.first_name),
            last_name=ProfileService.name(data.last_name),
            middle_name=ProfileService.name(data.middle_name) if data.middle_name is not None else None,
            password_hash=await self._passwords.hash(data.password),
        )
        await self._users.create(user)
        workspace = Workspace(user_uuid=user.id, is_primary=True)
        await self._workspaces.create(workspace)
        self._tokens.issue(user.id, user.token_version)
        return ProfileService.view(user, workspace.id)
