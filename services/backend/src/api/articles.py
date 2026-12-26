from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from core.entities import User
from core.schemas.api import (
    ArticleCreate,
    ArticleDetail,
    ArticleInfo,
    ArticleMove,
    ArticleName,
    ArticleSave,
    ArticleSelection,
    ErrorResponse,
)
from core.services import ArticleService
from depends.auth import current_user, current_user_for_update
from depends.services import get_article_service

router = APIRouter(
    prefix="/api/knowledge/articles",
    tags=["База знаний"],
    responses={401: {"model": ErrorResponse, "description": "Ошибка авторизации"}},
)


@router.get("")
async def all_articles(
    current: Annotated[tuple[User, UUID], Depends(current_user)],
    service: Annotated[ArticleService, Depends(get_article_service)],
) -> list[ArticleInfo]:
    return await service.all(current[0].id)


@router.post("")
async def create_article(
    data: ArticleCreate,
    current: Annotated[tuple[User, UUID], Depends(current_user_for_update)],
    service: Annotated[ArticleService, Depends(get_article_service)],
) -> ArticleInfo:
    return await service.create(current[0].id, data.name, data.parent_uuid)


@router.post("/{article_id}/rename", status_code=204)
async def rename_article(
    article_id: UUID,
    data: ArticleName,
    current: Annotated[tuple[User, UUID], Depends(current_user_for_update)],
    service: Annotated[ArticleService, Depends(get_article_service)],
) -> None:
    await service.rename(current[0].id, article_id, data.name)


@router.post("/move", status_code=204)
async def move_articles(
    data: ArticleMove,
    current: Annotated[tuple[User, UUID], Depends(current_user_for_update)],
    service: Annotated[ArticleService, Depends(get_article_service)],
) -> None:
    await service.move(current[0].id, data.uuids, data.target_folder_uuid)


@router.post("/delete", status_code=204)
async def delete_articles(
    data: ArticleSelection,
    current: Annotated[tuple[User, UUID], Depends(current_user_for_update)],
    service: Annotated[ArticleService, Depends(get_article_service)],
) -> None:
    await service.delete(current[0].id, data.uuids)


@router.get("/{article_id}")
async def get_article(
    article_id: UUID,
    current: Annotated[tuple[User, UUID], Depends(current_user)],
    service: Annotated[ArticleService, Depends(get_article_service)],
) -> ArticleDetail:
    return await service.get(current[0].id, article_id)


@router.post("/{article_id}", status_code=204)
async def save_article(
    article_id: UUID,
    data: ArticleSave,
    current: Annotated[tuple[User, UUID], Depends(current_user_for_update)],
    service: Annotated[ArticleService, Depends(get_article_service)],
) -> None:
    await service.save(current[0].id, article_id, data.markdown)
