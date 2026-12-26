from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from core.entities import User
from core.schemas.api import ErrorResponse, WorkspaceInfo, WorkspaceList, WorkspaceName
from core.services import WorkspaceService
from depends.auth import current_user, current_user_for_update, integration_user, integration_user_for_update
from depends.services import get_workspace_service

router = APIRouter(
    prefix="/api/workspaces",
    tags=["Воркспейсы"],
    responses={401: {"model": ErrorResponse, "description": "Ошибка авторизации"}},
)
integration_router = APIRouter(
    prefix="/api/integrations/workspaces",
    tags=["Интеграции"],
    responses={401: {"model": ErrorResponse, "description": "Ошибка авторизации"}},
)


@router.get("")
async def list_workspaces(
    current: Annotated[tuple[User, UUID], Depends(current_user)],
    service: Annotated[WorkspaceService, Depends(get_workspace_service)],
) -> WorkspaceList:
    return await service.list(current[0].id)


@router.post("")
async def create_workspace(
    data: WorkspaceName,
    current: Annotated[tuple[User, UUID], Depends(current_user_for_update)],
    service: Annotated[WorkspaceService, Depends(get_workspace_service)],
) -> WorkspaceInfo:
    return await service.create(current[0].id, data.name)


@router.post("/{workspace_id}")
async def update_workspace(
    workspace_id: UUID,
    data: WorkspaceName,
    current: Annotated[tuple[User, UUID], Depends(current_user_for_update)],
    service: Annotated[WorkspaceService, Depends(get_workspace_service)],
) -> WorkspaceInfo:
    return await service.rename(current[0].id, workspace_id, data.name)


@router.post("/{workspace_id}/primary", status_code=204)
async def set_primary_workspace(
    workspace_id: UUID,
    current: Annotated[tuple[User, UUID], Depends(current_user_for_update)],
    service: Annotated[WorkspaceService, Depends(get_workspace_service)],
) -> None:
    await service.set_primary(current[0].id, workspace_id)


@router.delete("/{workspace_id}", status_code=204)
async def delete_workspace(
    workspace_id: UUID,
    current: Annotated[tuple[User, UUID], Depends(current_user_for_update)],
    service: Annotated[WorkspaceService, Depends(get_workspace_service)],
    replacement_uuid: Annotated[UUID | None, Query(description="Преемник при удалении основного")] = None,
) -> None:
    await service.delete(current[0].id, workspace_id, replacement_uuid)


@integration_router.get("")
async def list_integration_workspaces(
    current: Annotated[tuple[User, UUID], Depends(integration_user)],
    service: Annotated[WorkspaceService, Depends(get_workspace_service)],
) -> WorkspaceList:
    return await service.list(current[0].id)


@integration_router.post("")
async def create_integration_workspace(
    data: WorkspaceName,
    current: Annotated[tuple[User, UUID], Depends(integration_user_for_update)],
    service: Annotated[WorkspaceService, Depends(get_workspace_service)],
) -> WorkspaceInfo:
    return await service.create(current[0].id, data.name)


@integration_router.post("/{workspace_id}")
async def update_integration_workspace(
    workspace_id: UUID,
    data: WorkspaceName,
    current: Annotated[tuple[User, UUID], Depends(integration_user_for_update)],
    service: Annotated[WorkspaceService, Depends(get_workspace_service)],
) -> WorkspaceInfo:
    return await service.rename(current[0].id, workspace_id, data.name)


@integration_router.post("/{workspace_id}/primary", status_code=204)
async def set_primary_integration_workspace(
    workspace_id: UUID,
    current: Annotated[tuple[User, UUID], Depends(integration_user_for_update)],
    service: Annotated[WorkspaceService, Depends(get_workspace_service)],
) -> None:
    await service.set_primary(current[0].id, workspace_id)


@integration_router.delete("/{workspace_id}", status_code=204)
async def delete_integration_workspace(
    workspace_id: UUID,
    current: Annotated[tuple[User, UUID], Depends(integration_user_for_update)],
    service: Annotated[WorkspaceService, Depends(get_workspace_service)],
    replacement_uuid: Annotated[UUID | None, Query(description="Преемник при удалении основного")] = None,
) -> None:
    await service.delete(current[0].id, workspace_id, replacement_uuid)
