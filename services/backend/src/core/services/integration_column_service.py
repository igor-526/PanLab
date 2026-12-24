from uuid import UUID

from core.entities import ColumnType, CosmeticColumn
from core.exceptions import ClientError
from core.protocols.repositories import CosmeticColumnRepositoryProtocol, CosmeticRepositoryProtocol
from core.schemas.api import (
    ColumnSettings,
    ColumnStyle,
    DictionaryOptionInput,
    DictionaryOptionOutput,
    FormulaDraft,
    IntegrationColumnCreate,
    IntegrationColumnUpdate,
    IntegrationOptionList,
)

from .cosmetic_column_service import CosmeticColumnService


class IntegrationColumnService:
    """Изменение колонок для интеграций: настройки приходят частично, служебные поля берутся из хранилища."""

    def __init__(
        self,
        service: CosmeticColumnService,
        columns: CosmeticColumnRepositoryProtocol,
        rows: CosmeticRepositoryProtocol,
    ) -> None:
        self._service = service
        self._columns = columns
        self._rows = rows

    @staticmethod
    def style(hint: str = "") -> ColumnStyle:
        return ColumnStyle(hint=hint, align="left", bold=False, italic=False, underline=False)

    @staticmethod
    def current_settings(workspace: UUID, current: CosmeticColumn, columns: list[CosmeticColumn]) -> ColumnSettings:
        """Настройки существующей колонки в форме, которую принимает CosmeticColumnService.change."""
        formula = None
        if current.formula_expression is not None:
            context = CosmeticColumnService.formula_context(workspace, CosmeticColumnService.formula_sources(columns))
            formula = FormulaDraft(
                expression=current.formula_expression, context=context, revision=current.formula_revision
            )
        options = [DictionaryOptionInput(uuid=option.uuid, label=option.label) for option in current.options or []]
        return ColumnSettings(
            title=current.title,
            type=current.type,
            editable=current.editable,
            header=ColumnStyle.model_validate(current.header),
            cell=ColumnStyle.model_validate(current.cell),
            fill=current.fill,
            multiple=current.multiple,
            options=options if current.type == ColumnType.DICTIONARY else None,
            formula=formula,
        )

    async def find(self, workspace: UUID, column: UUID) -> tuple[CosmeticColumn, list[CosmeticColumn]]:
        columns = await self._columns.all(workspace)
        for item in columns:
            if item.id == column:
                return item, columns
        raise ClientError("Колонка не найдена")

    async def create(self, workspace: UUID, data: IntegrationColumnCreate) -> UUID:
        settings = ColumnSettings(
            title=data.title,
            type=data.type,
            editable=data.editable,
            header=self.style(data.hint),
            cell=self.style(),
            fill=data.fill,
            multiple=data.multiple,
            options=data.options,
        )
        return await self._service.create(workspace, settings)

    async def update(self, workspace: UUID, column: UUID, data: IntegrationColumnUpdate) -> None:
        current, columns = await self.find(workspace, column)
        settings = self.current_settings(workspace, current, columns)
        changes = data.model_dump(exclude_unset=True)
        hint = changes.pop("hint", None)
        if hint is not None:
            settings.header = settings.header.model_copy(update={"hint": hint})
        # Явный null снимает заливку, а для остальных полей null означает «не менять».
        for name, value in changes.items():
            if value is not None or name == "fill":
                setattr(settings, name, value)
        await self._service.change(workspace, column, settings, self._rows)

    async def set_options(
        self, workspace: UUID, column: UUID, options: list[DictionaryOptionInput]
    ) -> IntegrationOptionList:
        current, columns = await self.find(workspace, column)
        if current.type != ColumnType.DICTIONARY:
            raise ClientError("Колонка не является справочником")
        settings = self.current_settings(workspace, current, columns)
        settings.options = options
        await self._service.change(workspace, column, settings, self._rows)
        updated, _ = await self.find(workspace, column)
        return IntegrationOptionList(
            options=[DictionaryOptionOutput(uuid=o.uuid, label=o.label) for o in updated.options or []]
        )

    async def change_formula(self, workspace: UUID, column: UUID, expression: str, revision: int) -> None:
        current, columns = await self.find(workspace, column)
        if current.formula_expression is None:
            raise ClientError("У этой колонки нет формулы")
        settings = self.current_settings(workspace, current, columns)
        if settings.formula is not None:
            settings.formula = settings.formula.model_copy(update={"expression": expression, "revision": revision})
        await self._service.change(workspace, column, settings, self._rows)
