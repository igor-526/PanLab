from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncSession

from core.entities import Workspace
from models import workspaces


class WorkspaceRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, workspace: Workspace) -> None:
        await self._session.execute(
            insert(workspaces).values(uuid=workspace.id, user_id=workspace.user_id, created_at=workspace.created_at)
        )
