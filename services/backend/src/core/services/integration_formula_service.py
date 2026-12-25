from uuid import UUID

from core.exceptions import ClientError
from core.protocols.repositories import CosmeticColumnRepositoryProtocol
from core.schemas.api import (
    ColumnSettings,
    FormulaDraft,
    FormulaPreviewRequest,
    IntegrationFormulaCheck,
    IntegrationFormulaColumn,
    IntegrationFormulaValidation,
)

from .cosmetic_column_service import CosmeticColumnService
from .cosmetic_table_service import CosmeticTableService
from .integration_column_service import IntegrationColumnService


class IntegrationFormulaService:
    """Формулы для интеграций: контекст источников и ревизию подставляет сервер, а не клиент."""

    def __init__(
        self,
        service: CosmeticColumnService,
        table: CosmeticTableService,
        columns: CosmeticColumnRepositoryProtocol,
        editor: IntegrationColumnService,
    ) -> None:
        self._service = service
        self._table = table
        self._columns = columns
        self._editor = editor

    async def _context(self, workspace: UUID) -> str:
        sources = CosmeticColumnService.formula_sources(await self._columns.all(workspace))
        return CosmeticColumnService.formula_context(workspace, sources)

    async def validate(self, workspace: UUID, check: IntegrationFormulaCheck) -> IntegrationFormulaValidation:
        revision = None
        if check.column is not None:
            try:
                current, _ = await self._editor.find(workspace, check.column)
            except ClientError as error:
                return IntegrationFormulaValidation(valid=False, errors=[error.detail], preview=[])
            revision = current.formula_revision
        draft = FormulaPreviewRequest(
            expression=check.expression,
            context=await self._context(workspace),
            revision=revision,
            type=check.type,
            column=check.column,
        )
        try:
            preview = await self._table.formula_preview(workspace, draft)
        except ClientError as error:
            return IntegrationFormulaValidation(valid=False, errors=[error.detail], preview=[])
        errors = [
            f"«{row.name}»: {row.issue.message}" for row in preview.rows if row.issue and row.issue.kind == "error"
        ]
        errors += [
            f"Агрегат {item.expression}: {item.issue.message}"
            for item in preview.aggregates
            if item.issue and item.issue.kind == "error"
        ]
        return IntegrationFormulaValidation(
            valid=not errors,
            errors=errors,
            preview=preview.rows,
            aggregates=preview.aggregates,
            dependencies=preview.dependencies,
            warnings=preview.warnings,
        )

    async def create(self, workspace: UUID, data: IntegrationFormulaColumn) -> UUID:
        style = self._editor.style
        settings = ColumnSettings(
            title=data.title,
            type=data.type,
            editable=False,
            header=style(data.hint),
            cell=style(),
            fill=data.fill,
            formula=FormulaDraft(expression=data.expression, context=await self._context(workspace), revision=None),
        )
        return await self._service.create(workspace, settings)

    async def update(self, workspace: UUID, column: UUID, expression: str, revision: int) -> None:
        await self._editor.change_formula(workspace, column, expression, revision)
