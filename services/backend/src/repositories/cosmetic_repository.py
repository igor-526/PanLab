from uuid import UUID

from sqlalchemy import bindparam, delete, func, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from core.entities import CellValue, Cosmetic
from models import cosmetic_values, cosmetics


class CosmeticRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def all(self, workspace: UUID, *, limit: int | None = None, offset: int = 0) -> list[Cosmetic]:
        query = (
            select(cosmetics.c.uuid, cosmetics.c.name)
            .where(cosmetics.c.workspace_uuid == workspace)
            .order_by(cosmetics.c.uuid)
        )
        page = await self._session.execute(query.limit(limit).offset(offset))
        rows = {row.uuid: Cosmetic(id=row.uuid, name=row.name) for row in page}
        if not rows:
            return []
        values = select(cosmetic_values).where(cosmetic_values.c.workspace_uuid == workspace)
        if limit is not None or offset:
            values = values.where(cosmetic_values.c.row_uuid.in_(rows))
        for item in await self._session.execute(values):
            if item.row_uuid in rows:
                rows[item.row_uuid].values[item.column_uuid] = item.value
        return list(rows.values())

    async def one(self, workspace: UUID, row: UUID) -> Cosmetic | None:
        query = select(cosmetics.c.uuid, cosmetics.c.name).where(
            cosmetics.c.workspace_uuid == workspace, cosmetics.c.uuid == row
        )
        found = (await self._session.execute(query)).first()
        if found is None:
            return None
        cosmetic = Cosmetic(id=found.uuid, name=found.name)
        values = select(cosmetic_values.c.column_uuid, cosmetic_values.c.value).where(
            cosmetic_values.c.workspace_uuid == workspace, cosmetic_values.c.row_uuid == row
        )
        for item in await self._session.execute(values):
            cosmetic.values[item.column_uuid] = item.value
        return cosmetic

    async def count(self, workspace: UUID) -> int:
        query = select(func.count()).select_from(cosmetics).where(cosmetics.c.workspace_uuid == workspace)
        return await self._session.scalar(query) or 0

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

    async def column_values(self, workspace: UUID, column: UUID) -> dict[UUID, CellValue]:
        query = select(cosmetic_values.c.row_uuid, cosmetic_values.c.value).where(
            cosmetic_values.c.workspace_uuid == workspace, cosmetic_values.c.column_uuid == column
        )
        return {row.row_uuid: row.value for row in await self._session.execute(query)}

    async def update_column_values(self, workspace: UUID, column: UUID, changes: dict[UUID, CellValue]) -> None:
        scope = (cosmetic_values.c.workspace_uuid == workspace, cosmetic_values.c.column_uuid == column)
        cleared = [{"target_row": row} for row, value in changes.items() if value is None]
        if cleared:
            await self._session.execute(
                delete(cosmetic_values).where(*scope, cosmetic_values.c.row_uuid == bindparam("target_row")), cleared
            )
        retained = [{"target_row": row, "new_value": value} for row, value in changes.items() if value is not None]
        if retained:
            await self._session.execute(
                update(cosmetic_values)
                .where(*scope, cosmetic_values.c.row_uuid == bindparam("target_row"))
                .values(value=bindparam("new_value")),
                retained,
            )
