from uuid import UUID

from sqlalchemy import delete, insert, select, update
from sqlalchemy.engine import RowMapping
from sqlalchemy.ext.asyncio import AsyncSession

from core.schemas.api import FilterPresetDetail, FilterPresetInfo, TableSelection
from models import filter_presets, workspaces

_SUMMARY = (filter_presets.c.uuid, filter_presets.c.name)
_DETAIL = (*_SUMMARY, filter_presets.c.snapshot)


class FilterPresetRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    @staticmethod
    def _detail(row: RowMapping) -> FilterPresetDetail:
        return FilterPresetDetail(uuid=row.uuid, name=row.name, **row.snapshot)

    async def lock_workspace(self, workspace: UUID, *, read: bool = False) -> None:
        await self._session.execute(
            select(workspaces.c.uuid).where(workspaces.c.uuid == workspace).with_for_update(read=read)
        )

    async def list_presets(self, workspace: UUID) -> list[FilterPresetInfo]:
        query = (
            select(*_SUMMARY)
            .where(filter_presets.c.workspace_uuid == workspace)
            .order_by(filter_presets.c.normalized_name)
        )
        return [FilterPresetInfo.model_validate(row) for row in (await self._session.execute(query)).mappings()]

    async def get(self, workspace: UUID, preset_id: UUID) -> FilterPresetDetail | None:
        query = select(*_DETAIL).where(
            filter_presets.c.workspace_uuid == workspace, filter_presets.c.uuid == preset_id
        )
        row = (await self._session.execute(query)).mappings().one_or_none()
        return self._detail(row) if row is not None else None

    async def snapshots(self, workspace: UUID) -> list[FilterPresetDetail]:
        query = select(*_DETAIL).where(filter_presets.c.workspace_uuid == workspace)
        return [self._detail(row) for row in (await self._session.execute(query)).mappings()]

    async def name_taken(self, workspace: UUID, normalized_name: str, except_id: UUID | None = None) -> bool:
        query = select(filter_presets.c.uuid).where(
            filter_presets.c.workspace_uuid == workspace, filter_presets.c.normalized_name == normalized_name
        )
        if except_id is not None:
            query = query.where(filter_presets.c.uuid != except_id)
        return await self._session.scalar(query) is not None

    async def create(self, workspace: UUID, preset: FilterPresetDetail) -> None:
        await self._session.execute(
            insert(filter_presets).values(
                uuid=preset.uuid,
                workspace_uuid=workspace,
                name=preset.name,
                normalized_name=preset.name.casefold(),
                snapshot=preset.model_dump(mode="json", exclude={"uuid", "name"}),
            )
        )

    async def rename(self, workspace: UUID, preset_id: UUID, name: str) -> None:
        await self._session.execute(
            update(filter_presets)
            .where(filter_presets.c.workspace_uuid == workspace, filter_presets.c.uuid == preset_id)
            .values(name=name, normalized_name=name.casefold())
        )

    async def delete(self, workspace: UUID, preset_id: UUID) -> bool:
        query = (
            delete(filter_presets)
            .where(filter_presets.c.workspace_uuid == workspace, filter_presets.c.uuid == preset_id)
            .returning(filter_presets.c.uuid)
        )
        return await self._session.scalar(query) is not None

    async def save_snapshot(self, workspace: UUID, preset_id: UUID, snapshot: TableSelection) -> None:
        await self._session.execute(
            update(filter_presets)
            .where(filter_presets.c.workspace_uuid == workspace, filter_presets.c.uuid == preset_id)
            .values(snapshot=snapshot.model_dump(mode="json"))
        )
