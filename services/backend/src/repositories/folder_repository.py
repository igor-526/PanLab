from uuid import UUID

from sqlalchemy import delete, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from core.schemas.api import FolderInfo
from models import articles, folders


class FolderRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def all(self, workspace: UUID) -> list[FolderInfo]:
        query = (
            select(folders.c.uuid, folders.c.name, folders.c.parent_uuid)
            .where(folders.c.workspace_uuid == workspace)
            .order_by(folders.c.name, folders.c.uuid)
        )
        rows = (await self._session.execute(query)).mappings()
        return [FolderInfo.model_validate(row) for row in rows]

    async def create(self, workspace: UUID, data: FolderInfo) -> None:
        await self._session.execute(insert(folders).values(workspace_uuid=workspace, **data.model_dump()))

    async def rename(self, workspace: UUID, folder_id: UUID, name: str) -> bool:
        query = (
            update(folders)
            .where(folders.c.workspace_uuid == workspace, folders.c.uuid == folder_id)
            .values(name=name)
            .returning(folders.c.uuid)
        )
        return (await self._session.scalar(query)) is not None

    async def existing(self, workspace: UUID, ids: set[UUID]) -> set[UUID]:
        query = select(folders.c.uuid).where(folders.c.workspace_uuid == workspace, folders.c.uuid.in_(ids))
        return set(await self._session.scalars(query))

    async def move(self, workspace: UUID, ids: set[UUID], target: UUID | None) -> None:
        await self._session.execute(
            update(folders)
            .where(folders.c.workspace_uuid == workspace, folders.c.uuid.in_(ids))
            .values(parent_uuid=target)
        )

    async def delete(self, workspace: UUID, ids: set[UUID]) -> None:
        await self._session.execute(
            delete(folders).where(folders.c.workspace_uuid == workspace, folders.c.uuid.in_(ids))
        )

    async def parents(self, workspace: UUID) -> dict[UUID, UUID | None]:
        query = select(folders.c.uuid, folders.c.parent_uuid).where(folders.c.workspace_uuid == workspace)
        return {key: parent for key, parent in await self._session.execute(query)}

    async def has_contents(self, workspace: UUID, ids: set[UUID]) -> bool:
        for table in (folders, articles):
            query = (
                select(table.c.uuid).where(table.c.workspace_uuid == workspace, table.c.parent_uuid.in_(ids)).limit(1)
            )
            if await self._session.scalar(query) is not None:
                return True
        return False
