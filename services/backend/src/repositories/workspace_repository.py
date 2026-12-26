from uuid import UUID

from sqlalchemy import delete, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from core.entities import Workspace
from core.schemas.api import WorkspaceInfo
from models import users, workspaces

_INFO = (workspaces.c.uuid, workspaces.c.name, workspaces.c.is_primary)


class WorkspaceRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    @staticmethod
    def _owner(user_uuid: UUID):
        return select(users.c.id).where(users.c.uuid == user_uuid).scalar_subquery()

    async def create(self, workspace: Workspace) -> None:
        await self._session.execute(
            insert(workspaces).values(
                uuid=workspace.id,
                user_id=self._owner(workspace.user_uuid),
                name=workspace.name,
                is_primary=workspace.is_primary,
                created_at=workspace.created_at,
            )
        )

    async def all(self, user_uuid: UUID) -> list[WorkspaceInfo]:
        query = (
            select(*_INFO)
            .where(workspaces.c.user_id == self._owner(user_uuid))
            .order_by(workspaces.c.is_primary.desc(), workspaces.c.id)
        )
        return [WorkspaceInfo.model_validate(row) for row in (await self._session.execute(query)).mappings()]

    async def get(self, user_uuid: UUID, workspace_uuid: UUID) -> WorkspaceInfo | None:
        query = select(*_INFO).where(
            workspaces.c.user_id == self._owner(user_uuid), workspaces.c.uuid == workspace_uuid
        )
        row = (await self._session.execute(query)).mappings().one_or_none()
        return WorkspaceInfo.model_validate(row) if row is not None else None

    async def rename(self, user_uuid: UUID, workspace_uuid: UUID, name: str) -> WorkspaceInfo | None:
        query = (
            update(workspaces)
            .where(workspaces.c.user_id == self._owner(user_uuid), workspaces.c.uuid == workspace_uuid)
            .values(name=name)
            .returning(*_INFO)
        )
        row = (await self._session.execute(query)).mappings().one_or_none()
        return WorkspaceInfo.model_validate(row) if row is not None else None

    async def set_primary(self, user_uuid: UUID, workspace_uuid: UUID) -> None:
        owned = update(workspaces).where(workspaces.c.user_id == self._owner(user_uuid))
        # Снять старую отметку до установки новой требует частичный уникальный индекс.
        await self._session.execute(owned.where(workspaces.c.is_primary).values(is_primary=False))
        await self._session.execute(owned.where(workspaces.c.uuid == workspace_uuid).values(is_primary=True))

    async def delete(self, user_uuid: UUID, workspace_uuid: UUID) -> None:
        await self._session.execute(
            delete(workspaces).where(
                workspaces.c.user_id == self._owner(user_uuid), workspaces.c.uuid == workspace_uuid
            )
        )
