from uuid import UUID

from core.schemas import CellInput, CellWrite, Created, RowName

from .integration_client import IntegrationClient

ROOT = "/api/integrations/cosmetics/rows"


class RowRepository(IntegrationClient):
    """Запись строк таблицы косметики через интеграционное API backend."""

    async def create(self, token: str, name: str) -> Created:
        response = await self._send("POST", ROOT, token, RowName(name=name).model_dump_json())
        return Created.model_validate(response.json())

    async def rename(self, token: str, row: UUID, name: str) -> None:
        await self._send("POST", f"{ROOT}/{row}", token, RowName(name=name).model_dump_json())

    async def delete(self, token: str, row: UUID) -> None:
        await self._send("DELETE", f"{ROOT}/{row}", token)

    async def write_cell(self, token: str, row: UUID, column: UUID, value: CellInput) -> None:
        await self._send("POST", f"{ROOT}/{row}/cells/{column}", token, CellWrite(value=value).model_dump_json())
