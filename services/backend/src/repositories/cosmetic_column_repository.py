from uuid import UUID

from sqlalchemy import bindparam, delete, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from core.entities import CosmeticColumn
from models import cosmetic_columns


class CosmeticColumnRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def all(self, workspace: UUID) -> list[CosmeticColumn]:
        query = (
            select(cosmetic_columns, cosmetic_columns.c.uuid.label("id"))
            .where(cosmetic_columns.c.workspace_uuid == workspace)
            .order_by(cosmetic_columns.c.position)
        )
        return [CosmeticColumn.model_validate(row) for row in (await self._session.execute(query)).mappings()]

    async def get(self, workspace: UUID, column: UUID) -> CosmeticColumn | None:
        query = select(cosmetic_columns, cosmetic_columns.c.uuid.label("id")).where(
            cosmetic_columns.c.workspace_uuid == workspace, cosmetic_columns.c.uuid == column
        )
        row = (await self._session.execute(query)).mappings().one_or_none()
        return CosmeticColumn.model_validate(row) if row else None

    async def create(self, workspace: UUID, column: CosmeticColumn) -> None:
        await self._session.execute(
            insert(cosmetic_columns).values(
                workspace_uuid=workspace, uuid=column.id, **column.model_dump(exclude={"id"})
            )
        )

    async def update(self, workspace: UUID, column: CosmeticColumn) -> None:
        await self._session.execute(
            update(cosmetic_columns)
            .where(cosmetic_columns.c.workspace_uuid == workspace, cosmetic_columns.c.uuid == column.id)
            .values(**column.model_dump(exclude={"id", "type"}))
        )

    async def reorder(self, workspace: UUID, uuids: list[UUID]) -> None:
        if uuids:
            query = (
                update(cosmetic_columns)
                .where(
                    cosmetic_columns.c.workspace_uuid == workspace, cosmetic_columns.c.uuid == bindparam("column_id")
                )
                .values(position=bindparam("new_position"))
            )
            await self._session.execute(query, [{"column_id": key, "new_position": i} for i, key in enumerate(uuids)])

    async def delete(self, workspace: UUID, column: UUID) -> bool:
        query = (
            delete(cosmetic_columns)
            .where(cosmetic_columns.c.workspace_uuid == workspace, cosmetic_columns.c.uuid == column)
            .returning(cosmetic_columns.c.uuid)
        )
        return await self._session.scalar(query) is not None
