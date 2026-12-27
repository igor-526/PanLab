from uuid import UUID

from core.schemas import Created, FilterPreset, FilterPresetList
from core.schemas.api import FilterPresetCreate, FilterPresetName

from .integration_client import IntegrationClient

ROOT = "/api/integrations/cosmetics/presets"


class FilterPresetRepository(IntegrationClient):
    """Управление пресетами через интеграционное API backend."""

    async def list(self, token: str) -> FilterPresetList:
        response = await self._send("GET", ROOT, token)
        return self._parse(response, FilterPresetList, wrap="presets")

    async def get(self, token: str, preset_id: UUID) -> FilterPreset:
        response = await self._send("GET", f"{ROOT}/{preset_id}", token)
        return self._parse(response, FilterPreset)

    async def create(self, token: str, preset: FilterPresetCreate) -> Created:
        response = await self._send("POST", ROOT, token, preset.model_dump_json())
        return self._parse(response, Created)

    async def rename(self, token: str, preset_id: UUID, name: FilterPresetName) -> None:
        await self._send("POST", f"{ROOT}/{preset_id}", token, name.model_dump_json())

    async def delete(self, token: str, preset_id: UUID) -> None:
        await self._send("DELETE", f"{ROOT}/{preset_id}", token)
