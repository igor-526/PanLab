from uuid import UUID

from core.entities import ColumnType
from core.schemas import Created, FormulaCheckBody, FormulaColumnBody, FormulaUpdateBody, FormulaValidation

from .integration_client import IntegrationClient

ROOT = "/api/integrations/cosmetics"


class FormulaRepository(IntegrationClient):
    """Проверка и сохранение формул через интеграционное API backend."""

    async def validate(
        self, token: str, expression: str, column_type: ColumnType, column: UUID | None
    ) -> FormulaValidation:
        body = FormulaCheckBody(expression=expression, type=column_type, column=column).model_dump_json()
        response = await self._send("POST", f"{ROOT}/formulas/validate", token, body)
        return FormulaValidation.model_validate(response.json())

    async def create(self, token: str, title: str, column_type: ColumnType, expression: str) -> Created:
        body = FormulaColumnBody(title=title, type=column_type, expression=expression).model_dump_json()
        response = await self._send("POST", f"{ROOT}/columns/formula", token, body)
        return Created.model_validate(response.json())

    async def update(self, token: str, column: UUID, expression: str, revision: int) -> None:
        body = FormulaUpdateBody(expression=expression, revision=revision).model_dump_json()
        await self._send("POST", f"{ROOT}/columns/{column}/formula", token, body)
