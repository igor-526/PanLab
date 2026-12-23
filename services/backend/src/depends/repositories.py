from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from core.protocols.repositories import UserRepositoryProtocol, WorkspaceRepositoryProtocol
from repositories.user_repository import UserRepository
from repositories.workspace_repository import WorkspaceRepository
from utils.database import get_session


def get_users(session: Annotated[AsyncSession, Depends(get_session, scope="function")]) -> UserRepositoryProtocol:
    return UserRepository(session)


def get_workspaces(
    session: Annotated[AsyncSession, Depends(get_session, scope="function")],
) -> WorkspaceRepositoryProtocol:
    return WorkspaceRepository(session)
