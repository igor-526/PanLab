from typing import Annotated

from fastapi import Depends

from core.protocols.repositories import UserRepositoryProtocol, WorkspaceRepositoryProtocol
from core.protocols.utils import PasswordProtocol, TokenProtocol
from core.services import AuthService, ProfileService, RegistrationService, SessionService

from .repositories import get_users, get_workspaces
from .utils import get_passwords, get_tokens


def get_registration(
    users: Annotated[UserRepositoryProtocol, Depends(get_users)],
    workspaces: Annotated[WorkspaceRepositoryProtocol, Depends(get_workspaces)],
    passwords: Annotated[PasswordProtocol, Depends(get_passwords)],
    tokens: Annotated[TokenProtocol, Depends(get_tokens)],
) -> RegistrationService:
    return RegistrationService(users, workspaces, passwords, tokens)


def get_auth(
    users: Annotated[UserRepositoryProtocol, Depends(get_users)],
    passwords: Annotated[PasswordProtocol, Depends(get_passwords)],
    tokens: Annotated[TokenProtocol, Depends(get_tokens)],
) -> AuthService:
    return AuthService(users, passwords, tokens)


def get_profile(
    users: Annotated[UserRepositoryProtocol, Depends(get_users)],
    passwords: Annotated[PasswordProtocol, Depends(get_passwords)],
) -> ProfileService:
    return ProfileService(users, passwords)


def get_session_service(
    users: Annotated[UserRepositoryProtocol, Depends(get_users)],
    tokens: Annotated[TokenProtocol, Depends(get_tokens)],
) -> SessionService:
    return SessionService(users, tokens)
