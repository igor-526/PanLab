from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from core.protocols.repositories import (
    ArticleRepositoryProtocol,
    FolderRepositoryProtocol,
    UserRepositoryProtocol,
    WorkspaceRepositoryProtocol,
)
from repositories.article_repository import ArticleRepository
from repositories.folder_repository import FolderRepository
from repositories.user_repository import UserRepository
from repositories.workspace_repository import WorkspaceRepository
from utils.database import get_session


def get_users(session: Annotated[AsyncSession, Depends(get_session, scope="function")]) -> UserRepositoryProtocol:
    return UserRepository(session)


def get_workspaces(
    session: Annotated[AsyncSession, Depends(get_session, scope="function")],
) -> WorkspaceRepositoryProtocol:
    return WorkspaceRepository(session)


def get_folders(session: Annotated[AsyncSession, Depends(get_session, scope="function")]) -> FolderRepositoryProtocol:
    return FolderRepository(session)


def get_articles(
    session: Annotated[AsyncSession, Depends(get_session, scope="function")],
) -> ArticleRepositoryProtocol:
    return ArticleRepository(session)
