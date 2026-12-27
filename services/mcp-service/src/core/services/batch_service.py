from uuid import UUID

from core.protocols.repositories import BatchRepositoryProtocol, CosmeticRepositoryProtocol
from core.protocols.utils import TokenProtocol
from core.schemas import BatchResult, CosmeticRows


class BatchService:
    """Пакеты операций и чтение нескольких строк, без бизнес-проверок: их выполняет backend."""

    def __init__(
        self, batches: BatchRepositoryProtocol, cosmetics: CosmeticRepositoryProtocol, token: TokenProtocol
    ) -> None:
        self._batches = batches
        self._cosmetics = cosmetics
        self._token = token

    async def apply(self, operations: list[dict[str, object]], dry_run: bool, destructive: bool) -> BatchResult:
        return await self._batches.apply(self._token.current(), operations, dry_run, destructive)

    async def rows(self, rows: list[UUID], column_uuids: list[UUID] | None = None) -> CosmeticRows:
        return await self._cosmetics.rows(self._token.current(), rows, column_uuids)
