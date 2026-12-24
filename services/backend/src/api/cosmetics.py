from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from core.entities import CellValue, User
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
    ErrorResponse,
    FormulaPreview,
    FormulaPreviewRequest,
    Pagination,
    TableQuery,
)
from core.services import CosmeticCellService, CosmeticColumnService, CosmeticService, CosmeticTableService
from depends.auth import current_user, current_user_for_update
from depends.repositories import get_cosmetics
from depends.services import (
    get_cosmetic_cell_service,
    get_cosmetic_column_service,
    get_cosmetic_service,
    get_cosmetic_table_service,
)

router = APIRouter(
    prefix="/api/cosmetics",
    tags=["Косметика"],
    responses={401: {"model": ErrorResponse, "description": "Ошибка авторизации"}},
)


@router.get("")
async def cosmetics_table(
    current: Annotated[tuple[User, UUID], Depends(current_user)],
    service: Annotated[CosmeticTableService, Depends(get_cosmetic_table_service)],
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT, description="Число строк на странице")] = DEFAULT_LIMIT,
    offset: Annotated[int, Query(ge=0, le=MAX_OFFSET, description="Сколько строк пропустить")] = 0,
) -> CosmeticTable:
    return await service.table(current[1], TableQuery(pagination=Pagination(limit=limit, offset=offset)))


@router.post("/query")
async def query_cosmetics_table(
    data: TableQuery,
    current: Annotated[tuple[User, UUID], Depends(current_user)],
    service: Annotated[CosmeticTableService, Depends(get_cosmetic_table_service)],
) -> CosmeticTable:
    return await service.table(current[1], data)


@router.post("/rows", status_code=204)
async def create_cosmetic(
    data: CosmeticName,
    current: Annotated[tuple[User, UUID], Depends(current_user_for_update)],
    service: Annotated[CosmeticService, Depends(get_cosmetic_service)],
) -> None:
    await service.create(current[1], data.name)


@router.post("/rows/{row}", status_code=204)
async def rename_cosmetic(
    row: UUID,
    data: CosmeticName,
    current: Annotated[tuple[User, UUID], Depends(current_user_for_update)],
    service: Annotated[CosmeticService, Depends(get_cosmetic_service)],
) -> None:
    await service.rename(current[1], row, data.name)


@router.delete("/rows/{row}", status_code=204)
async def delete_cosmetic(
    row: UUID,
    current: Annotated[tuple[User, UUID], Depends(current_user_for_update)],
    service: Annotated[CosmeticService, Depends(get_cosmetic_service)],
) -> None:
    await service.delete(current[1], row)


@router.post("/rows/{row}/cells/{column}", status_code=204)
async def save_cosmetic_cell(
    row: UUID,
    column: UUID,
    data: dict[str, CellValue],
    current: Annotated[tuple[User, UUID], Depends(current_user_for_update)],
    service: Annotated[CosmeticCellService, Depends(get_cosmetic_cell_service)],
) -> None:
    await service.save(current[1], row, column, data)


@router.get("/columns/preview")
async def preview_cosmetic_column(
    name: str,
    current: Annotated[tuple[User, UUID], Depends(current_user)],
    service: Annotated[CosmeticColumnService, Depends(get_cosmetic_column_service)],
    uuid: UUID | None = None,
) -> ColumnKey:
    return await service.preview(current[1], name, uuid)


@router.post("/columns", status_code=204)
async def create_cosmetic_column(
    data: ColumnSettings,
    current: Annotated[tuple[User, UUID], Depends(current_user_for_update)],
    service: Annotated[CosmeticColumnService, Depends(get_cosmetic_column_service)],
) -> None:
    await service.create(current[1], data)


@router.post("/columns/order", status_code=204)
async def reorder_cosmetic_columns(
    data: ColumnOrder,
    current: Annotated[tuple[User, UUID], Depends(current_user_for_update)],
    service: Annotated[CosmeticColumnService, Depends(get_cosmetic_column_service)],
) -> None:
    await service.reorder(current[1], data.uuids)


@router.post("/columns/formula-preview")
async def preview_cosmetic_formula(
    data: FormulaPreviewRequest,
    current: Annotated[tuple[User, UUID], Depends(current_user_for_update)],
    service: Annotated[CosmeticTableService, Depends(get_cosmetic_table_service)],
) -> FormulaPreview:
    return await service.formula_preview(current[1], data)


@router.post("/columns/{column}", status_code=204)
async def update_cosmetic_column(
    column: UUID,
    data: ColumnSettings,
    current: Annotated[tuple[User, UUID], Depends(current_user_for_update)],
    service: Annotated[CosmeticColumnService, Depends(get_cosmetic_column_service)],
    rows: Annotated[CosmeticRepositoryProtocol, Depends(get_cosmetics)],
) -> None:
    await service.change(current[1], column, data, rows)


@router.post("/columns/{column}/pin", status_code=204)
async def pin_cosmetic_column(
    column: UUID,
    data: ColumnPin,
    current: Annotated[tuple[User, UUID], Depends(current_user_for_update)],
    service: Annotated[CosmeticColumnService, Depends(get_cosmetic_column_service)],
) -> None:
    await service.pin(current[1], column, data.pinned)


@router.delete("/columns/{column}", status_code=204)
async def delete_cosmetic_column(
    column: UUID,
    current: Annotated[tuple[User, UUID], Depends(current_user_for_update)],
    service: Annotated[CosmeticColumnService, Depends(get_cosmetic_column_service)],
) -> None:
    await service.delete(current[1], column)
