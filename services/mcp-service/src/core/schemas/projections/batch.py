from uuid import UUID

from pydantic import Field

from core.schemas.baseschema import BaseSchema

from .cosmetics import CosmeticRow, Option


class BatchSample(BaseSchema):
    """Пример затронутой строки."""

    uuid: UUID = Field(default=..., description="UUID строки")
    name: str = Field(default=..., description="Наименование")


class BatchOptions(BaseSchema):
    """Варианты справочника после операции."""

    column: UUID = Field(default=..., description="UUID колонки")
    options: list[Option] = Field(default=..., description="Варианты с UUID")


class BatchOperationResult(BaseSchema):
    """Результат одной операции пакета."""

    index: int = Field(default=..., description="Номер операции с нуля")
    op: str = Field(default=..., description="Тип операции")
    created: list[UUID] = Field(default=..., description="UUID созданных колонок или строк по порядку запроса")
    affected: int | None = Field(default=..., description="Число затронутых строк")
    samples: list[BatchSample] = Field(default=..., description="До 5 затронутых строк")
    options: list[BatchOptions] = Field(default=..., description="Варианты изменённых справочников")


class BatchResult(BaseSchema):
    """Итог пакета в порядке запроса."""

    dry_run: bool = Field(default=..., description="Пакет откачен, данные не менялись")
    results: list[BatchOperationResult] = Field(default=..., description="Результаты операций по порядку")


class CosmeticRows(BaseSchema):
    """Строки в порядке запроса."""

    rows: list[CosmeticRow] = Field(default=..., description="Строки")
