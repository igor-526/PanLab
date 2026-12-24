from typing import Protocol

from core.schemas import BatchResult


class BatchRepositoryProtocol(Protocol):
    async def apply(
        self, token: str, operations: list[dict[str, object]], dry_run: bool, destructive: bool
    ) -> BatchResult: ...
