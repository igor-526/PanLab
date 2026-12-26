from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from core.entities import User
from core.schemas.api import ErrorResponse, FolderCreate, FolderInfo, FolderMove, FolderName, FolderSelection
from core.services import FolderService
from depends.auth import current_user, current_user_for_update
from depends.services import get_folder_service

router = APIRouter(
    prefix="/api/knowledge/folders",
    tags=["База знаний"],
    responses={401: {"model": ErrorResponse, "description": "Ошибка авторизации"}},
)


@router.get("")
async def all_folders(
    current: Annotated[tuple[User, UUID], Depends(current_user)],
    service: Annotated[FolderService, Depends(get_folder_service)],
) -> list[FolderInfo]:
    return await service.all(current[0].id)


@router.post("")
async def create_folder(
    data: FolderCreate,
    current: Annotated[tuple[User, UUID], Depends(current_user_for_update)],
    service: Annotated[FolderService, Depends(get_folder_service)],
) -> FolderInfo:
    return await service.create(current[0].id, data.name, data.parent_uuid)


@router.post("/{folder_id}/rename", status_code=204)
async def rename_folder(
    folder_id: UUID,
    data: FolderName,
    current: Annotated[tuple[User, UUID], Depends(current_user_for_update)],
    service: Annotated[FolderService, Depends(get_folder_service)],
) -> None:
    await service.rename(current[0].id, folder_id, data.name)


@router.post("/move", status_code=204)
async def move_folders(
    data: FolderMove,
    current: Annotated[tuple[User, UUID], Depends(current_user_for_update)],
    service: Annotated[FolderService, Depends(get_folder_service)],
) -> None:
    await service.move(current[0].id, data.uuids, data.target_folder_uuid)


@router.post("/delete", status_code=204)
async def delete_folders(
    data: FolderSelection,
    current: Annotated[tuple[User, UUID], Depends(current_user_for_update)],
    service: Annotated[FolderService, Depends(get_folder_service)],
) -> None:
    await service.delete(current[0].id, data.uuids)
