from uuid import UUID

from core.protocols.repositories import FilterPresetRepositoryProtocol
from core.protocols.utils import TokenProtocol
from core.schemas import Created, Done, FilterPreset, FilterPresetList
from core.schemas.api import FilterPresetCreate, FilterPresetName


class FilterPresetService:
    """Управляет пресетами текущего воркспейса от имени владельца токена."""

    def __init__(self, presets: FilterPresetRepositoryProtocol, token: TokenProtocol) -> None:
        self._presets = presets
        self._token = token

    async def list(self) -> FilterPresetList:
        return await self._presets.list(self._token.current())

    async def get(self, preset_id: UUID) -> FilterPreset:
        return await self._presets.get(self._token.current(), preset_id)

    async def create(self, preset: FilterPresetCreate) -> Created:
        return await self._presets.create(self._token.current(), preset)

    async def rename(self, preset_id: UUID, name: str) -> Done:
        await self._presets.rename(self._token.current(), preset_id, FilterPresetName(name=name))
        return Done(ok=True)

    async def delete(self, preset_id: UUID) -> Done:
        await self._presets.delete(self._token.current(), preset_id)
        return Done(ok=True)
