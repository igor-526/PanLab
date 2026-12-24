from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from core.entities import User
from core.schemas.api import (
    ErrorResponse,
    IntegrationQueryResult,
    IntegrationRow,
    IntegrationSchema,
    Profile,
    TableQuery,
)
from core.services import CosmeticIntegrationService, ProfileService
from depends.auth import integration_user
from depends.services import get_cosmetic_integration_service

router = APIRouter(
    prefix="/api/integrations",
    tags=["Интеграции"],
    responses={401: {"model": ErrorResponse, "description": "Токен недействителен"}},
)


@router.get("/me")
async def me(current: Annotated[tuple[User, UUID], Depends(integration_user)]) -> Profile:
    return ProfileService.view(*current)


@router.get("/cosmetics/schema")
async def cosmetics_schema(
    current: Annotated[tuple[User, UUID], Depends(integration_user)],
    service: Annotated[CosmeticIntegrationService, Depends(get_cosmetic_integration_service)],
) -> IntegrationSchema:
    return await service.schema(current[1])


@router.post("/cosmetics/query")
async def query_cosmetics(
    data: TableQuery,
    current: Annotated[tuple[User, UUID], Depends(integration_user)],
    service: Annotated[CosmeticIntegrationService, Depends(get_cosmetic_integration_service)],
) -> IntegrationQueryResult:
    return await service.query(current[1], data)


@router.get("/cosmetics/rows/{row}")
async def cosmetic_row(
    row: UUID,
    current: Annotated[tuple[User, UUID], Depends(integration_user)],
    service: Annotated[CosmeticIntegrationService, Depends(get_cosmetic_integration_service)],
) -> IntegrationRow:
    return await service.row(current[1], row)
