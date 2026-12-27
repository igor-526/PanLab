from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BeforeValidator

from api.http_errors import PRESET_NOT_FOUND
from core.entities import User
from core.schemas.api import (
    BatchRequest,
    BatchResult,
    ColumnOrder,
    ColumnPin,
    CosmeticName,
    ErrorResponse,
    FilterPresetCreate,
    FilterPresetDetail,
    FilterPresetInfo,
    FilterPresetName,
    IntegrationCellInput,
    IntegrationColumnCreate,
    IntegrationColumnUpdate,
    IntegrationCreated,
    IntegrationFormulaCheck,
    IntegrationFormulaColumn,
    IntegrationFormulaUpdate,
    IntegrationFormulaValidation,
    IntegrationOptionList,
    IntegrationOptions,
    IntegrationQueryResult,
    IntegrationRow,
    IntegrationRowIds,
    IntegrationRowList,
    IntegrationSchema,
    Profile,
    TableQuery,
)
from core.services import (
    CosmeticBatchService,
    CosmeticCellService,
    CosmeticColumnService,
    CosmeticIntegrationService,
    CosmeticService,
    CosmeticTableService,
    FilterPresetService,
    IntegrationColumnService,
    IntegrationFormulaService,
    ProfileService,
)
from depends.auth import integration_user
from depends.services import (
    get_cosmetic_batch_service,
    get_cosmetic_cell_service,
    get_cosmetic_column_service,
    get_cosmetic_integration_service,
    get_cosmetic_service,
    get_cosmetic_table_service,
    get_filter_preset_service,
    get_integration_column_service,
    get_integration_formula_service,
)
from depends.workspaces import integration_workspace, integration_workspace_for_update

router = APIRouter(
    prefix="/api/integrations",
    tags=["Интеграции"],
    responses={401: {"model": ErrorResponse, "description": "Токен недействителен"}},
)


def _decode_columns(value: object) -> object:
    return [] if value == [""] else value


@router.get("/me")
async def me(current: Annotated[tuple[User, UUID], Depends(integration_user)]) -> Profile:
    return ProfileService.view(*current)


@router.get("/cosmetics/schema")
async def cosmetics_schema(
    workspace: Annotated[UUID, Depends(integration_workspace)],
    service: Annotated[CosmeticIntegrationService, Depends(get_cosmetic_integration_service)],
) -> IntegrationSchema:
    return await service.schema(workspace)


@router.post("/cosmetics/query", responses=PRESET_NOT_FOUND)
async def query_cosmetics(
    data: TableQuery,
    workspace: Annotated[UUID, Depends(integration_workspace)],
    service: Annotated[CosmeticIntegrationService, Depends(get_cosmetic_integration_service)],
) -> IntegrationQueryResult:
    return await service.query(workspace, data)


@router.get("/cosmetics/rows/{row}")
async def cosmetic_row(
    row: UUID,
    workspace: Annotated[UUID, Depends(integration_workspace)],
    service: Annotated[CosmeticIntegrationService, Depends(get_cosmetic_integration_service)],
    column_uuids: Annotated[
        list[UUID] | None,
        BeforeValidator(_decode_columns, json_schema_input_type=list[UUID | Literal[""]] | None),
        Query(description="Повторяемый UUID колонки. Один пустой параметр оставляет только наименование"),
    ] = None,
) -> IntegrationRow:
    return await service.row(workspace, row, column_uuids)


@router.post("/cosmetics/rows/get")
async def cosmetic_rows(
    data: IntegrationRowIds,
    workspace: Annotated[UUID, Depends(integration_workspace)],
    service: Annotated[CosmeticIntegrationService, Depends(get_cosmetic_integration_service)],
) -> IntegrationRowList:
    return await service.rows(workspace, data.rows, data.column_uuids)


@router.post("/cosmetics/batch")
async def cosmetic_batch(
    data: BatchRequest,
    workspace: Annotated[UUID, Depends(integration_workspace_for_update)],
    service: Annotated[CosmeticBatchService, Depends(get_cosmetic_batch_service)],
) -> BatchResult:
    return await service.run(workspace, data.operations, data.dry_run, destructive=False)


@router.post("/cosmetics/batch/destructive")
async def cosmetic_destructive_batch(
    data: BatchRequest,
    workspace: Annotated[UUID, Depends(integration_workspace_for_update)],
    service: Annotated[CosmeticBatchService, Depends(get_cosmetic_batch_service)],
) -> BatchResult:
    return await service.run(workspace, data.operations, data.dry_run, destructive=True)


@router.post("/cosmetics/rows")
async def create_cosmetic_row(
    data: CosmeticName,
    workspace: Annotated[UUID, Depends(integration_workspace_for_update)],
    service: Annotated[CosmeticService, Depends(get_cosmetic_service)],
) -> IntegrationCreated:
    return IntegrationCreated(uuid=await service.create(workspace, data.name))


@router.post("/cosmetics/rows/{row}", status_code=204)
async def rename_cosmetic_row(
    row: UUID,
    data: CosmeticName,
    workspace: Annotated[UUID, Depends(integration_workspace_for_update)],
    service: Annotated[CosmeticService, Depends(get_cosmetic_service)],
) -> None:
    await service.rename(workspace, row, data.name)


@router.delete("/cosmetics/rows/{row}", status_code=204)
async def delete_cosmetic_row(
    row: UUID,
    workspace: Annotated[UUID, Depends(integration_workspace_for_update)],
    service: Annotated[CosmeticService, Depends(get_cosmetic_service)],
) -> None:
    await service.delete(workspace, row)


@router.post("/cosmetics/rows/{row}/cells/{column}", status_code=204)
async def write_cosmetic_cell(
    row: UUID,
    column: UUID,
    data: IntegrationCellInput,
    workspace: Annotated[UUID, Depends(integration_workspace_for_update)],
    service: Annotated[CosmeticCellService, Depends(get_cosmetic_cell_service)],
) -> None:
    await service.write(workspace, row, column, data.value)


@router.post("/cosmetics/columns")
async def create_cosmetic_column(
    data: IntegrationColumnCreate,
    workspace: Annotated[UUID, Depends(integration_workspace_for_update)],
    service: Annotated[IntegrationColumnService, Depends(get_integration_column_service)],
) -> IntegrationCreated:
    return IntegrationCreated(uuid=await service.create(workspace, data))


@router.post("/cosmetics/columns/order", status_code=204)
async def reorder_cosmetic_columns(
    data: ColumnOrder,
    workspace: Annotated[UUID, Depends(integration_workspace_for_update)],
    service: Annotated[CosmeticColumnService, Depends(get_cosmetic_column_service)],
) -> None:
    await service.reorder(workspace, data.uuids)


@router.post("/cosmetics/columns/formula")
async def create_formula_column(
    data: IntegrationFormulaColumn,
    workspace: Annotated[UUID, Depends(integration_workspace_for_update)],
    service: Annotated[IntegrationFormulaService, Depends(get_integration_formula_service)],
) -> IntegrationCreated:
    return IntegrationCreated(uuid=await service.create(workspace, data))


@router.post("/cosmetics/columns/{column}", status_code=204)
async def update_cosmetic_column(
    column: UUID,
    data: IntegrationColumnUpdate,
    workspace: Annotated[UUID, Depends(integration_workspace_for_update)],
    service: Annotated[IntegrationColumnService, Depends(get_integration_column_service)],
) -> None:
    await service.update(workspace, column, data)


@router.delete("/cosmetics/columns/{column}", status_code=204)
async def delete_cosmetic_column(
    column: UUID,
    workspace: Annotated[UUID, Depends(integration_workspace_for_update)],
    service: Annotated[CosmeticColumnService, Depends(get_cosmetic_column_service)],
) -> None:
    await service.delete(workspace, column)


@router.post("/cosmetics/columns/{column}/pin", status_code=204)
async def pin_cosmetic_column(
    column: UUID,
    data: ColumnPin,
    workspace: Annotated[UUID, Depends(integration_workspace_for_update)],
    service: Annotated[CosmeticColumnService, Depends(get_cosmetic_column_service)],
) -> None:
    await service.pin(workspace, column, data.pinned)


@router.post("/cosmetics/columns/{column}/options")
async def set_dictionary_options(
    column: UUID,
    data: IntegrationOptions,
    workspace: Annotated[UUID, Depends(integration_workspace_for_update)],
    service: Annotated[IntegrationColumnService, Depends(get_integration_column_service)],
) -> IntegrationOptionList:
    return await service.set_options(workspace, column, data.options)


@router.post("/cosmetics/columns/{column}/formula", status_code=204)
async def update_formula(
    column: UUID,
    data: IntegrationFormulaUpdate,
    workspace: Annotated[UUID, Depends(integration_workspace_for_update)],
    service: Annotated[IntegrationFormulaService, Depends(get_integration_formula_service)],
) -> None:
    await service.update(workspace, column, data.expression, data.revision)


@router.post("/cosmetics/formulas/validate")
async def validate_formula(
    data: IntegrationFormulaCheck,
    workspace: Annotated[UUID, Depends(integration_workspace)],
    service: Annotated[IntegrationFormulaService, Depends(get_integration_formula_service)],
) -> IntegrationFormulaValidation:
    return await service.validate(workspace, data)


@router.get("/cosmetics/presets")
async def list_filter_presets(
    workspace: Annotated[UUID, Depends(integration_workspace)],
    service: Annotated[FilterPresetService, Depends(get_filter_preset_service)],
) -> list[FilterPresetInfo]:
    return await service.list_presets(workspace)


@router.post("/cosmetics/presets")
async def create_filter_preset(
    data: FilterPresetCreate,
    workspace: Annotated[UUID, Depends(integration_workspace_for_update)],
    service: Annotated[FilterPresetService, Depends(get_filter_preset_service)],
    table: Annotated[CosmeticTableService, Depends(get_cosmetic_table_service)],
) -> IntegrationCreated:
    return IntegrationCreated(uuid=await service.create(workspace, data, table.validate_selection))


@router.get("/cosmetics/presets/{preset_id}", responses=PRESET_NOT_FOUND)
async def get_filter_preset(
    preset_id: UUID,
    workspace: Annotated[UUID, Depends(integration_workspace)],
    service: Annotated[FilterPresetService, Depends(get_filter_preset_service)],
) -> FilterPresetDetail:
    return await service.get(workspace, preset_id)


@router.post("/cosmetics/presets/{preset_id}", status_code=204, responses=PRESET_NOT_FOUND)
async def rename_filter_preset(
    preset_id: UUID,
    data: FilterPresetName,
    workspace: Annotated[UUID, Depends(integration_workspace_for_update)],
    service: Annotated[FilterPresetService, Depends(get_filter_preset_service)],
) -> None:
    await service.rename(workspace, preset_id, data.name)


@router.delete("/cosmetics/presets/{preset_id}", status_code=204, responses=PRESET_NOT_FOUND)
async def delete_filter_preset(
    preset_id: UUID,
    workspace: Annotated[UUID, Depends(integration_workspace_for_update)],
    service: Annotated[FilterPresetService, Depends(get_filter_preset_service)],
) -> None:
    await service.delete(workspace, preset_id)
