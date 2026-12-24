from uuid import UUID

from core.schemas import (
    ColumnChanges,
    ColumnCreate,
    ColumnOrderBody,
    Created,
    OptionInput,
    OptionList,
    OptionsBody,
    PinBody,
)

from .integration_client import IntegrationClient

ROOT = "/api/integrations/cosmetics/columns"


class ColumnRepository(IntegrationClient):
    """Изменение колонок таблицы косметики через интеграционное API backend."""

    async def create(self, token: str, data: ColumnCreate) -> Created:
        response = await self._send("POST", ROOT, token, data.model_dump_json())
        return Created.model_validate(response.json())

    async def update(self, token: str, column: UUID, changes: ColumnChanges) -> None:
        # Только заданные поля: backend отличает явный null от отсутствующего поля.
        await self._send("POST", f"{ROOT}/{column}", token, changes.model_dump_json(exclude_unset=True))

    async def delete(self, token: str, column: UUID) -> None:
        await self._send("DELETE", f"{ROOT}/{column}", token)

    async def reorder(self, token: str, uuids: list[UUID]) -> None:
        await self._send("POST", f"{ROOT}/order", token, ColumnOrderBody(uuids=uuids).model_dump_json())

    async def pin(self, token: str, column: UUID, pinned: bool) -> None:
        await self._send("POST", f"{ROOT}/{column}/pin", token, PinBody(pinned=pinned).model_dump_json())

    async def set_options(self, token: str, column: UUID, options: list[OptionInput]) -> OptionList:
        body = OptionsBody(options=options).model_dump_json()
        response = await self._send("POST", f"{ROOT}/{column}/options", token, body)
        return OptionList.model_validate(response.json())
