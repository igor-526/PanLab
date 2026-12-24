from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends

from core.entities import User
from core.schemas.api import (
    AuthSettings,
    ErrorResponse,
    IntegrationTokenIssued,
    IntegrationTokenStatus,
    Login,
    PasswordChange,
    Profile,
    ProfileUpdate,
    Registration,
)
from core.services import AuthService, IntegrationTokenService, ProfileService, RegistrationService, SessionService
from depends.auth import check_registration, current_user, current_user_for_update, refresh_claims
from depends.services import get_auth, get_integration_token, get_profile, get_registration, get_session_service
from depends.utils import get_settings, get_tokens
from settings import Settings
from utils.tokens import TokenCookies

router = APIRouter(prefix="/api/auth", tags=["Авторизация"])
UNAUTHORIZED: dict[int | str, dict[str, Any]] = {401: {"model": ErrorResponse, "description": "Ошибка авторизации"}}


@router.get("/settings")
async def auth_settings(settings: Annotated[Settings, Depends(get_settings)]) -> AuthSettings:
    return RegistrationService.settings(settings.registration_enabled)


@router.post("/register", dependencies=[Depends(check_registration)])
async def register(data: Registration, service: Annotated[RegistrationService, Depends(get_registration)]) -> Profile:
    return await service.register(data)


@router.post("/login", responses=UNAUTHORIZED)
async def login(data: Login, service: Annotated[AuthService, Depends(get_auth)]) -> Profile:
    return await service.login(data)


@router.get("/me", responses=UNAUTHORIZED)
async def me(current: Annotated[tuple[User, UUID], Depends(current_user)]) -> Profile:
    return ProfileService.view(*current)


@router.post("/me", responses=UNAUTHORIZED)
async def edit_profile(
    data: ProfileUpdate,
    current: Annotated[tuple[User, UUID], Depends(current_user_for_update)],
    service: Annotated[ProfileService, Depends(get_profile)],
) -> Profile:
    return await service.update(*current, data)


@router.post("/change-password", status_code=204, responses=UNAUTHORIZED)
async def change_password(
    data: PasswordChange,
    current: Annotated[tuple[User, UUID], Depends(current_user_for_update)],
    service: Annotated[AuthService, Depends(get_auth)],
) -> None:
    await service.change_password(current[0], data)


@router.post("/refresh", status_code=204, responses=UNAUTHORIZED)
async def refresh(
    claims: Annotated[tuple[UUID, int], Depends(refresh_claims)],
    service: Annotated[SessionService, Depends(get_session_service)],
) -> None:
    await service.refresh(*claims)


@router.post("/logout", status_code=204)
async def logout(tokens: Annotated[TokenCookies, Depends(get_tokens)]) -> None:
    tokens.clear()


@router.get("/integration-token", responses=UNAUTHORIZED)
async def integration_token_status(
    current: Annotated[tuple[User, UUID], Depends(current_user)],
    service: Annotated[IntegrationTokenService, Depends(get_integration_token)],
) -> IntegrationTokenStatus:
    return await service.status(current[0])


@router.post("/integration-token", responses=UNAUTHORIZED)
async def issue_integration_token(
    current: Annotated[tuple[User, UUID], Depends(current_user_for_update)],
    service: Annotated[IntegrationTokenService, Depends(get_integration_token)],
) -> IntegrationTokenIssued:
    return await service.issue(current[0])


@router.delete("/integration-token", status_code=204, responses=UNAUTHORIZED)
async def revoke_integration_token(
    current: Annotated[tuple[User, UUID], Depends(current_user_for_update)],
    service: Annotated[IntegrationTokenService, Depends(get_integration_token)],
) -> None:
    await service.revoke(current[0])
