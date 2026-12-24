from uuid import UUID

from core.schemas import CosmeticQueryResult, CosmeticRow, TableQuery, TableSchema

from .integration_client import IntegrationClient

ROOT = "/api/integrations/cosmetics"


class CosmeticRepository(IntegrationClient):
    """Чтение таблицы косметики через интеграционное API backend."""

    async def schema(self, token: str) -> TableSchema:
        response = await self._send("GET", f"{ROOT}/schema", token)
        return self._parse(response, TableSchema)

    async def query(self, token: str, query: TableQuery) -> CosmeticQueryResult:
        response = await self._send("POST", f"{ROOT}/query", token, query.model_dump_json(exclude_none=False))
        return self._parse(response, CosmeticQueryResult)

    async def row(self, token: str, row: UUID) -> CosmeticRow:
        response = await self._send("GET", f"{ROOT}/rows/{row}", token)
        return self._parse(response, CosmeticRow)
