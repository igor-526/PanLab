from typing import Protocol
from uuid import UUID

from core.entities import ColumnType
from core.schemas import Created, FormulaValidation


class FormulaRepositoryProtocol(Protocol):
    async def validate(
        self, token: str, expression: str, column_type: ColumnType, column: UUID | None
    ) -> FormulaValidation: ...
    async def create(self, token: str, title: str, column_type: ColumnType, expression: str) -> Created: ...
    async def update(self, token: str, column: UUID, expression: str, revision: int) -> None: ...
