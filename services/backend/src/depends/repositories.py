from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from core.protocols.repositories import (
    ArticleRepositoryProtocol,
    CosmeticColumnRepositoryProtocol,
    CosmeticRepositoryProtocol,
    FilterPresetRepositoryProtocol,
    FolderRepositoryProtocol,
    IntegrationTokenRepositoryProtocol,
    UserRepositoryProtocol,
    WorkspaceRepositoryProtocol,
)
from repositories.article_repository import ArticleRepository
from repositories.cosmetic_column_repository import CosmeticColumnRepository
from repositories.cosmetic_repository import CosmeticRepository
from repositories.filter_preset_repository import FilterPresetRepository
from repositories.folder_repository import FolderRepository
from repositories.integration_token_repository import IntegrationTokenRepository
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


def get_cosmetics(
    session: Annotated[AsyncSession, Depends(get_session, scope="function")],
) -> CosmeticRepositoryProtocol:
    return CosmeticRepository(session)


def get_cosmetic_columns(
    session: Annotated[AsyncSession, Depends(get_session, scope="function")],
) -> CosmeticColumnRepositoryProtocol:
    return CosmeticColumnRepository(session)


def get_integration_tokens(
    session: Annotated[AsyncSession, Depends(get_session, scope="function")],
) -> IntegrationTokenRepositoryProtocol:
    return IntegrationTokenRepository(session)


def get_filter_presets(
    session: Annotated[AsyncSession, Depends(get_session, scope="function")],
) -> FilterPresetRepositoryProtocol:
    return FilterPresetRepository(session)
