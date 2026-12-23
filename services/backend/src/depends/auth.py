from typing import Annotated
from uuid import UUID

from fastapi import Depends

from core.entities import User
from core.protocols.utils import TokenProtocol
from core.services import RegistrationService, SessionService
from settings import Settings

from .services import get_session_service
from .utils import get_settings, get_tokens


def check_registration(settings: Annotated[Settings, Depends(get_settings)]) -> None:
    RegistrationService.ensure_enabled(settings.registration_enabled)


def access_claims(tokens: Annotated[TokenProtocol, Depends(get_tokens)]) -> tuple[UUID, int]:
    return tokens.read("access")


def refresh_claims(tokens: Annotated[TokenProtocol, Depends(get_tokens)]) -> tuple[UUID, int]:
    return tokens.read("refresh")


async def current_user(
    claims: Annotated[tuple[UUID, int], Depends(access_claims)],
    service: Annotated[SessionService, Depends(get_session_service)],
) -> tuple[User, UUID]:
    return await service.current(*claims)


async def current_user_for_update(
    claims: Annotated[tuple[UUID, int], Depends(access_claims)],
    service: Annotated[SessionService, Depends(get_session_service)],
) -> tuple[User, UUID]:
    return await service.current(*claims, lock=True)
