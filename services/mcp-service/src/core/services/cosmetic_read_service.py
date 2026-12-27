from uuid import UUID

from core.protocols.repositories import CosmeticRepositoryProtocol
from core.protocols.utils import TokenProtocol
from core.schemas import (
    CosmeticPage,
    CosmeticRow,
    FilterSpec,
    Pagination,
    SortRule,
    TableQuery,
    TableSchema,
    TotalRule,
)


class CosmeticReadService:
    """Чтение таблицы косметики. Границы страницы проверяет backend, чтобы ошибка имела его текст."""

    def __init__(self, cosmetics: CosmeticRepositoryProtocol, token: TokenProtocol) -> None:
        self._cosmetics = cosmetics
        self._token = token

    async def schema(self) -> TableSchema:
        return await self._cosmetics.schema(self._token.current())

    async def search(
        self,
        filter_spec: FilterSpec | None,
        sort: list[SortRule] | None,
        limit: int,
        offset: int,
        totals: list[TotalRule] | None = None,
        column_uuids: list[UUID] | None = None,
        *,
        preset_id: UUID | None = None,
    ) -> CosmeticPage:
        query = TableQuery(
            pagination=Pagination(limit=limit, offset=offset),
            filter=filter_spec or FilterSpec(),
            sort=sort or [],
            totals=totals or [],
            column_uuids=column_uuids,
            preset_id=preset_id,
        )
        result = await self._cosmetics.query(self._token.current(), query)
        reached = offset + len(result.rows)
        return CosmeticPage(
            total=result.total,
            rows=result.rows,
            totals=result.totals,
            next_offset=reached if reached < result.total else None,
        )

    async def row(self, row: UUID, column_uuids: list[UUID] | None = None) -> CosmeticRow:
        return await self._cosmetics.row(self._token.current(), row, column_uuids)
