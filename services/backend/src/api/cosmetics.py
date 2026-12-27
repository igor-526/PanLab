from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from api.http_errors import PRESET_NOT_FOUND
from core.entities import CellValue
from core.protocols.repositories import CosmeticRepositoryProtocol
from core.schemas.api import (
    DEFAULT_LIMIT,
    MAX_LIMIT,
    MAX_OFFSET,
    ColumnKey,
    ColumnOrder,
    ColumnPin,
    ColumnSettings,
    CosmeticName,
    CosmeticTable,
    CosmeticTableQuery,
    ErrorResponse,
    FilterPresetCreate,
    FilterPresetDetail,
    FilterPresetInfo,
    FilterPresetName,
    FormulaPreview,
    FormulaPreviewRequest,
    IntegrationCreated,
    Pagination,
    TableQuery,
)
from core.services import (
    CosmeticCellService,
    CosmeticColumnService,
    CosmeticService,
    CosmeticTableService,
    FilterPresetService,
)
from depends.repositories import get_cosmetics
from depends.services import (
    get_cosmetic_cell_service,
    get_cosmetic_column_service,
    get_cosmetic_service,
    get_cosmetic_table_service,
    get_filter_preset_service,
)
from depends.workspaces import current_workspace, current_workspace_for_update

router = APIRouter(
    prefix="/api/cosmetics",
    tags=["Косметика"],
    responses={401: {"model": ErrorResponse, "description": "Ошибка авторизации"}},
)


@router.get("")
async def cosmetics_table(
    workspace: Annotated[UUID, Depends(current_workspace)],
    service: Annotated[CosmeticTableService, Depends(get_cosmetic_table_service)],
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT, description="Число строк на странице")] = DEFAULT_LIMIT,
    offset: Annotated[int, Query(ge=0, le=MAX_OFFSET, description="Сколько строк пропустить")] = 0,
) -> CosmeticTable:
    return await service.table(workspace, TableQuery(pagination=Pagination(limit=limit, offset=offset)))


@router.post("/query", responses=PRESET_NOT_FOUND)
async def query_cosmetics_table(
    data: CosmeticTableQuery,
    workspace: Annotated[UUID, Depends(current_workspace)],
    service: Annotated[CosmeticTableService, Depends(get_cosmetic_table_service)],
) -> CosmeticTable:
    return await service.table(workspace, data, search=data.search)


@router.post("/rows", status_code=204)
async def create_cosmetic(
    data: CosmeticName,
    workspace: Annotated[UUID, Depends(current_workspace_for_update)],
    service: Annotated[CosmeticService, Depends(get_cosmetic_service)],
) -> None:
    await service.create(workspace, data.name)


@router.post("/rows/{row}", status_code=204)
async def rename_cosmetic(
    row: UUID,
    data: CosmeticName,
    workspace: Annotated[UUID, Depends(current_workspace_for_update)],
    service: Annotated[CosmeticService, Depends(get_cosmetic_service)],
) -> None:
    await service.rename(workspace, row, data.name)


@router.delete("/rows/{row}", status_code=204)
async def delete_cosmetic(
    row: UUID,
    workspace: Annotated[UUID, Depends(current_workspace_for_update)],
    service: Annotated[CosmeticService, Depends(get_cosmetic_service)],
) -> None:
    await service.delete(workspace, row)


@router.post("/rows/{row}/cells/{column}", status_code=204)
async def save_cosmetic_cell(
    row: UUID,
    column: UUID,
    data: dict[str, CellValue],
    workspace: Annotated[UUID, Depends(current_workspace_for_update)],
    service: Annotated[CosmeticCellService, Depends(get_cosmetic_cell_service)],
) -> None:
    await service.save(workspace, row, column, data)


@router.get("/columns/preview")
async def preview_cosmetic_column(
    name: str,
    workspace: Annotated[UUID, Depends(current_workspace)],
    service: Annotated[CosmeticColumnService, Depends(get_cosmetic_column_service)],
    uuid: UUID | None = None,
) -> ColumnKey:
    return await service.preview(workspace, name, uuid)


@router.post("/columns", status_code=204)
async def create_cosmetic_column(
    data: ColumnSettings,
    workspace: Annotated[UUID, Depends(current_workspace_for_update)],
    service: Annotated[CosmeticColumnService, Depends(get_cosmetic_column_service)],
) -> None:
    await service.create(workspace, data)


@router.post("/columns/order", status_code=204)
async def reorder_cosmetic_columns(
    data: ColumnOrder,
    workspace: Annotated[UUID, Depends(current_workspace_for_update)],
    service: Annotated[CosmeticColumnService, Depends(get_cosmetic_column_service)],
) -> None:
    await service.reorder(workspace, data.uuids)


@router.post("/columns/formula-preview")
async def preview_cosmetic_formula(
    data: FormulaPreviewRequest,
    workspace: Annotated[UUID, Depends(current_workspace)],
    service: Annotated[CosmeticTableService, Depends(get_cosmetic_table_service)],
) -> FormulaPreview:
    return await service.formula_preview(workspace, data)


@router.post("/columns/{column}", status_code=204)
async def update_cosmetic_column(
    column: UUID,
    data: ColumnSettings,
    workspace: Annotated[UUID, Depends(current_workspace_for_update)],
    service: Annotated[CosmeticColumnService, Depends(get_cosmetic_column_service)],
    rows: Annotated[CosmeticRepositoryProtocol, Depends(get_cosmetics)],
) -> None:
    await service.change(workspace, column, data, rows)


@router.post("/columns/{column}/pin", status_code=204)
async def pin_cosmetic_column(
    column: UUID,
    data: ColumnPin,
    workspace: Annotated[UUID, Depends(current_workspace_for_update)],
    service: Annotated[CosmeticColumnService, Depends(get_cosmetic_column_service)],
) -> None:
    await service.pin(workspace, column, data.pinned)


@router.delete("/columns/{column}", status_code=204)
async def delete_cosmetic_column(
    column: UUID,
    workspace: Annotated[UUID, Depends(current_workspace_for_update)],
    service: Annotated[CosmeticColumnService, Depends(get_cosmetic_column_service)],
) -> None:
    await service.delete(workspace, column)


@router.get("/presets")
async def list_filter_presets(
    workspace: Annotated[UUID, Depends(current_workspace)],
    service: Annotated[FilterPresetService, Depends(get_filter_preset_service)],
) -> list[FilterPresetInfo]:
    return await service.list_presets(workspace)


@router.post("/presets")
async def create_filter_preset(
    data: FilterPresetCreate,
    workspace: Annotated[UUID, Depends(current_workspace_for_update)],
    service: Annotated[FilterPresetService, Depends(get_filter_preset_service)],
    table: Annotated[CosmeticTableService, Depends(get_cosmetic_table_service)],
) -> IntegrationCreated:
    return IntegrationCreated(uuid=await service.create(workspace, data, table.validate_selection))


@router.get("/presets/{preset_id}", responses=PRESET_NOT_FOUND)
async def get_filter_preset(
    preset_id: UUID,
    workspace: Annotated[UUID, Depends(current_workspace)],
    service: Annotated[FilterPresetService, Depends(get_filter_preset_service)],
) -> FilterPresetDetail:
    return await service.get(workspace, preset_id)


@router.post("/presets/{preset_id}", status_code=204, responses=PRESET_NOT_FOUND)
async def rename_filter_preset(
    preset_id: UUID,
    data: FilterPresetName,
    workspace: Annotated[UUID, Depends(current_workspace_for_update)],
    service: Annotated[FilterPresetService, Depends(get_filter_preset_service)],
) -> None:
    await service.rename(workspace, preset_id, data.name)


@router.delete("/presets/{preset_id}", status_code=204, responses=PRESET_NOT_FOUND)
async def delete_filter_preset(
    preset_id: UUID,
    workspace: Annotated[UUID, Depends(current_workspace_for_update)],
    service: Annotated[FilterPresetService, Depends(get_filter_preset_service)],
) -> None:
    await service.delete(workspace, preset_id)
