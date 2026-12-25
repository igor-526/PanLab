from uuid import UUID

from core.entities import ColumnType
from core.exceptions import ClientError
from core.protocols.repositories import CosmeticRepositoryProtocol, FormulaRepositoryProtocol
from core.protocols.utils import TokenProtocol
from core.schemas import FormulaChange, FormulaValidation


class FormulaService:
    """Проверка, создание и изменение формул."""

    def __init__(
        self,
        formulas: FormulaRepositoryProtocol,
        cosmetics: CosmeticRepositoryProtocol,
        token: TokenProtocol,
    ) -> None:
        self._formulas = formulas
        self._cosmetics = cosmetics
        self._token = token

    async def validate(self, expression: str, column_type: ColumnType) -> FormulaValidation:
        return await self._formulas.validate(self._token.current(), expression, column_type, None)

    async def create(self, title: str, column_type: ColumnType, expression: str) -> FormulaChange:
        token = self._token.current()
        check = await self._formulas.validate(token, expression, column_type, None)
        # Ошибка разбора даёт пустое превью. Ошибки вычисления в строках сохранению не мешают.
        if not check.valid and not check.preview:
            return FormulaChange(saved=False, uuid=None, errors=check.errors, warnings=[], preview=[])
        created = await self._formulas.create(token, title, column_type, expression)
        return FormulaChange(
            saved=True,
            uuid=created.uuid,
            errors=[],
            warnings=check.errors + check.warnings,
            preview=check.preview,
            aggregates=check.aggregates,
            dependencies=check.dependencies,
        )

    async def update(self, column: UUID, expression: str) -> FormulaChange:
        token = self._token.current()
        schema = await self._cosmetics.schema(token)
        current = next((item for item in schema.columns if item.uuid == column), None)
        if current is None:
            raise ClientError("Колонка не найдена")
        if current.formula is None:
            raise ClientError("У этой колонки нет формулы. Создайте формульную колонку через create_formula_column")
        check = await self._formulas.validate(token, expression, ColumnType(current.type), column)
        if not check.valid and not check.preview:
            return FormulaChange(saved=False, uuid=None, errors=check.errors, warnings=[], preview=[])
        await self._formulas.update(token, column, expression, current.formula.revision)
        return FormulaChange(
            saved=True,
            uuid=None,
            errors=[],
            warnings=check.errors + check.warnings,
            preview=check.preview,
            aggregates=check.aggregates,
            dependencies=check.dependencies,
        )
