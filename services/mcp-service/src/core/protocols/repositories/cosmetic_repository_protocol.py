from typing import Protocol
from uuid import UUID

from core.schemas import CosmeticQueryResult, CosmeticRow, TableQuery, TableSchema


class CosmeticRepositoryProtocol(Protocol):
    async def schema(self, token: str) -> TableSchema: ...
    async def query(self, token: str, query: TableQuery) -> CosmeticQueryResult: ...
    async def row(self, token: str, row: UUID) -> CosmeticRow: ...
