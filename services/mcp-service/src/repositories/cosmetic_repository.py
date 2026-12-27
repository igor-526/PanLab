from uuid import UUID

from core.schemas import CosmeticQueryResult, CosmeticRow, CosmeticRows, RowIdsBody, TableQuery, TableSchema

from .integration_client import IntegrationClient

ROOT = "/api/integrations/cosmetics"


class CosmeticRepository(IntegrationClient):
    """Чтение таблицы косметики через интеграционное API backend."""

    async def schema(self, token: str) -> TableSchema:
        response = await self._send("GET", f"{ROOT}/schema", token)
        return self._parse(response, TableSchema)

    async def query(self, token: str, query: TableQuery) -> CosmeticQueryResult:
        include = {"preset_id", "pagination"} if query.preset_id is not None else None
        response = await self._send("POST", f"{ROOT}/query", token, query.model_dump_json(include=include))
        return self._parse(response, CosmeticQueryResult)

    async def rows(self, token: str, rows: list[UUID], column_uuids: list[UUID] | None = None) -> CosmeticRows:
        body = RowIdsBody(rows=rows, column_uuids=column_uuids).model_dump_json()
        response = await self._send("POST", f"{ROOT}/rows/get", token, body)
        return self._parse(response, CosmeticRows)

    async def row(self, token: str, row: UUID, column_uuids: list[UUID] | None = None) -> CosmeticRow:
        params = None
        if column_uuids is not None:
            params = {"column_uuids": [str(column) for column in column_uuids] or [""]}
        response = await self._send("GET", f"{ROOT}/rows/{row}", token, params=params)
        return self._parse(response, CosmeticRow)
