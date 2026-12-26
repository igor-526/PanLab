from typing import Annotated
from uuid import UUID

from fastapi import Depends, Query

from core.entities import User
from core.services import WorkspaceService

from .auth import current_user, current_user_for_update, integration_user, integration_user_for_update
from .services import get_workspace_service


async def current_workspace(
    current: Annotated[tuple[User, UUID], Depends(current_user)],
    service: Annotated[WorkspaceService, Depends(get_workspace_service)],
    workspace_uuid: Annotated[UUID | None, Query(description="UUID выбранного воркспейса")] = None,
) -> UUID:
    return await service.resolve(current[0].id, current[1], workspace_uuid)


async def current_workspace_for_update(
    current: Annotated[tuple[User, UUID], Depends(current_user_for_update)],
    service: Annotated[WorkspaceService, Depends(get_workspace_service)],
    workspace_uuid: Annotated[UUID | None, Query(description="UUID выбранного воркспейса")] = None,
) -> UUID:
    return await service.resolve(current[0].id, current[1], workspace_uuid, require_explicit_for_multiple=True)


async def integration_workspace(
    current: Annotated[tuple[User, UUID], Depends(integration_user)],
    service: Annotated[WorkspaceService, Depends(get_workspace_service)],
    workspace_uuid: Annotated[UUID | None, Query(description="UUID выбранного воркспейса")] = None,
) -> UUID:
    return await service.resolve(current[0].id, current[1], workspace_uuid)


async def integration_workspace_for_update(
    current: Annotated[tuple[User, UUID], Depends(integration_user_for_update)],
    service: Annotated[WorkspaceService, Depends(get_workspace_service)],
    workspace_uuid: Annotated[UUID | None, Query(description="UUID выбранного воркспейса")] = None,
) -> UUID:
    return await service.resolve(current[0].id, current[1], workspace_uuid)
