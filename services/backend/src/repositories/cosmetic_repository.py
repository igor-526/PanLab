from uuid import UUID

from sqlalchemy import delete, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from core.entities import CellValue, Cosmetic
from models import cosmetic_values, cosmetics


class CosmeticRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def all(self, workspace: UUID) -> list[Cosmetic]:
        query = (
            select(cosmetics.c.uuid, cosmetics.c.name)
            .where(cosmetics.c.workspace_uuid == workspace)
            .order_by(cosmetics.c.uuid)
        )
        rows = {row.uuid: Cosmetic(id=row.uuid, name=row.name) for row in await self._session.execute(query)}
        values = select(cosmetic_values).where(cosmetic_values.c.workspace_uuid == workspace)
        for item in await self._session.execute(values):
            if item.row_uuid in rows:
                rows[item.row_uuid].values[item.column_uuid] = item.value
        return list(rows.values())

    async def create(self, workspace: UUID, cosmetic: Cosmetic) -> None:
        await self._session.execute(
            insert(cosmetics).values(workspace_uuid=workspace, uuid=cosmetic.id, name=cosmetic.name)
        )

    async def rename(self, workspace: UUID, cosmetic: Cosmetic) -> bool:
        query = (
            update(cosmetics)
            .where(cosmetics.c.workspace_uuid == workspace, cosmetics.c.uuid == cosmetic.id)
            .values(name=cosmetic.name)
            .returning(cosmetics.c.uuid)
        )
        return await self._session.scalar(query) is not None

    async def delete(self, workspace: UUID, row: UUID) -> bool:
        query = (
            delete(cosmetics)
            .where(cosmetics.c.workspace_uuid == workspace, cosmetics.c.uuid == row)
            .returning(cosmetics.c.uuid)
        )
        return await self._session.scalar(query) is not None

    async def save_cell(self, workspace: UUID, row: UUID, column: UUID, value: CellValue) -> bool:
        query = select(cosmetics.c.uuid).where(cosmetics.c.workspace_uuid == workspace, cosmetics.c.uuid == row)
        if await self._session.scalar(query) is None:
            return False
        await self._session.execute(
            delete(cosmetic_values).where(
                cosmetic_values.c.workspace_uuid == workspace,
                cosmetic_values.c.row_uuid == row,
                cosmetic_values.c.column_uuid == column,
            )
        )
        if value is not None:
            await self._session.execute(
                insert(cosmetic_values).values(workspace_uuid=workspace, row_uuid=row, column_uuid=column, value=value)
            )
        return True
