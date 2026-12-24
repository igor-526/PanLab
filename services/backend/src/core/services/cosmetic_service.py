from uuid import UUID, uuid7

from core.entities import Cosmetic
from core.exceptions import ClientError
from core.protocols.repositories import CosmeticRepositoryProtocol


class CosmeticService:
    def __init__(self, rows: CosmeticRepositoryProtocol) -> None:
        self._rows = rows

    async def create(self, workspace: UUID, name: str) -> UUID:
        cosmetic = Cosmetic(id=uuid7(), name=name)
        await self._rows.create(workspace, cosmetic)
        return cosmetic.id

    async def rename(self, workspace: UUID, row: UUID, name: str) -> None:
        if not await self._rows.rename(workspace, Cosmetic(id=row, name=name)):
            raise ClientError("Средство не найдено")

    async def delete(self, workspace: UUID, row: UUID) -> None:
        if not await self._rows.delete(workspace, row):
            raise ClientError("Средство не найдено")
