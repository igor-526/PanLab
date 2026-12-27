from typing import Any
from uuid import UUID

from pydantic import ConfigDict, Field

from core.schemas.baseschema import BaseSchema


class BatchBody(BaseSchema):
    """Тело пакета: операции проверяет backend и возвращает индекс неверной операции."""

    model_config = ConfigDict(extra="forbid")
    operations: list[dict[str, Any]] = Field(default=..., description="Операции по порядку, у каждой поле op")
    dry_run: bool = Field(default=False, description="Выполнить и откатить, данные не меняются")


class RowIdsBody(BaseSchema):
    """Тело чтения нескольких строк."""

    model_config = ConfigDict(extra="forbid")
    rows: list[UUID] = Field(default=..., description="UUID строк")
    column_uuids: list[UUID] | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
        description="Колонки для выдачи: null возвращает все ячейки, пустой список оставляет только наименование",
    )
