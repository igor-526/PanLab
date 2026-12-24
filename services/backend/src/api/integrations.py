from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from core.entities import User
from core.schemas.api import ErrorResponse, Profile
from core.services import ProfileService
from depends.auth import integration_user

router = APIRouter(prefix="/api/integrations", tags=["Интеграции"])


@router.get("/me", responses={401: {"model": ErrorResponse, "description": "Токен недействителен"}})
async def me(current: Annotated[tuple[User, UUID], Depends(integration_user)]) -> Profile:
    return ProfileService.view(*current)
