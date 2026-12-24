from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from core.entities import User
from core.schemas.api import (
    BatchRequest,
    BatchResult,
    ColumnOrder,
    ColumnPin,
    CosmeticName,
    ErrorResponse,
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
    IntegrationColumnService,
    IntegrationFormulaService,
    ProfileService,
)
from depends.auth import integration_user, integration_user_for_update
from depends.services import (
    get_cosmetic_batch_service,
    get_cosmetic_cell_service,
    get_cosmetic_column_service,
    get_cosmetic_integration_service,
    get_cosmetic_service,
    get_integration_column_service,
    get_integration_formula_service,
)

router = APIRouter(
    prefix="/api/integrations",
    tags=["Интеграции"],
    responses={401: {"model": ErrorResponse, "description": "Токен недействителен"}},
)


@router.get("/me")
async def me(current: Annotated[tuple[User, UUID], Depends(integration_user)]) -> Profile:
    return ProfileService.view(*current)


@router.get("/cosmetics/schema")
async def cosmetics_schema(
    current: Annotated[tuple[User, UUID], Depends(integration_user)],
    service: Annotated[CosmeticIntegrationService, Depends(get_cosmetic_integration_service)],
) -> IntegrationSchema:
    return await service.schema(current[1])


@router.post("/cosmetics/query")
async def query_cosmetics(
    data: TableQuery,
    current: Annotated[tuple[User, UUID], Depends(integration_user)],
    service: Annotated[CosmeticIntegrationService, Depends(get_cosmetic_integration_service)],
) -> IntegrationQueryResult:
    return await service.query(current[1], data)


@router.get("/cosmetics/rows/{row}")
async def cosmetic_row(
    row: UUID,
    current: Annotated[tuple[User, UUID], Depends(integration_user)],
    service: Annotated[CosmeticIntegrationService, Depends(get_cosmetic_integration_service)],
) -> IntegrationRow:
    return await service.row(current[1], row)


@router.post("/cosmetics/rows/get")
async def cosmetic_rows(
    data: IntegrationRowIds,
    current: Annotated[tuple[User, UUID], Depends(integration_user)],
    service: Annotated[CosmeticIntegrationService, Depends(get_cosmetic_integration_service)],
) -> IntegrationRowList:
    return await service.rows(current[1], data.rows)


@router.post("/cosmetics/batch")
async def cosmetic_batch(
    data: BatchRequest,
    current: Annotated[tuple[User, UUID], Depends(integration_user_for_update)],
    service: Annotated[CosmeticBatchService, Depends(get_cosmetic_batch_service)],
) -> BatchResult:
    return await service.run(current[1], data.operations, data.dry_run, destructive=False)


@router.post("/cosmetics/batch/destructive")
async def cosmetic_destructive_batch(
    data: BatchRequest,
    current: Annotated[tuple[User, UUID], Depends(integration_user_for_update)],
    service: Annotated[CosmeticBatchService, Depends(get_cosmetic_batch_service)],
) -> BatchResult:
    return await service.run(current[1], data.operations, data.dry_run, destructive=True)


@router.post("/cosmetics/rows")
async def create_cosmetic_row(
    data: CosmeticName,
    current: Annotated[tuple[User, UUID], Depends(integration_user_for_update)],
    service: Annotated[CosmeticService, Depends(get_cosmetic_service)],
) -> IntegrationCreated:
    return IntegrationCreated(uuid=await service.create(current[1], data.name))


@router.post("/cosmetics/rows/{row}", status_code=204)
async def rename_cosmetic_row(
    row: UUID,
    data: CosmeticName,
    current: Annotated[tuple[User, UUID], Depends(integration_user_for_update)],
    service: Annotated[CosmeticService, Depends(get_cosmetic_service)],
) -> None:
    await service.rename(current[1], row, data.name)


@router.delete("/cosmetics/rows/{row}", status_code=204)
async def delete_cosmetic_row(
    row: UUID,
    current: Annotated[tuple[User, UUID], Depends(integration_user_for_update)],
    service: Annotated[CosmeticService, Depends(get_cosmetic_service)],
) -> None:
    await service.delete(current[1], row)


@router.post("/cosmetics/rows/{row}/cells/{column}", status_code=204)
async def write_cosmetic_cell(
    row: UUID,
    column: UUID,
    data: IntegrationCellInput,
    current: Annotated[tuple[User, UUID], Depends(integration_user_for_update)],
    service: Annotated[CosmeticCellService, Depends(get_cosmetic_cell_service)],
) -> None:
    await service.write(current[1], row, column, data.value)


@router.post("/cosmetics/columns")
async def create_cosmetic_column(
    data: IntegrationColumnCreate,
    current: Annotated[tuple[User, UUID], Depends(integration_user_for_update)],
    service: Annotated[IntegrationColumnService, Depends(get_integration_column_service)],
) -> IntegrationCreated:
    return IntegrationCreated(uuid=await service.create(current[1], data))


@router.post("/cosmetics/columns/order", status_code=204)
async def reorder_cosmetic_columns(
    data: ColumnOrder,
    current: Annotated[tuple[User, UUID], Depends(integration_user_for_update)],
    service: Annotated[CosmeticColumnService, Depends(get_cosmetic_column_service)],
) -> None:
    await service.reorder(current[1], data.uuids)


@router.post("/cosmetics/columns/formula")
async def create_formula_column(
    data: IntegrationFormulaColumn,
    current: Annotated[tuple[User, UUID], Depends(integration_user_for_update)],
    service: Annotated[IntegrationFormulaService, Depends(get_integration_formula_service)],
) -> IntegrationCreated:
    return IntegrationCreated(uuid=await service.create(current[1], data))


@router.post("/cosmetics/columns/{column}", status_code=204)
async def update_cosmetic_column(
    column: UUID,
    data: IntegrationColumnUpdate,
    current: Annotated[tuple[User, UUID], Depends(integration_user_for_update)],
    service: Annotated[IntegrationColumnService, Depends(get_integration_column_service)],
) -> None:
    await service.update(current[1], column, data)


@router.delete("/cosmetics/columns/{column}", status_code=204)
async def delete_cosmetic_column(
    column: UUID,
    current: Annotated[tuple[User, UUID], Depends(integration_user_for_update)],
    service: Annotated[CosmeticColumnService, Depends(get_cosmetic_column_service)],
) -> None:
    await service.delete(current[1], column)


@router.post("/cosmetics/columns/{column}/pin", status_code=204)
async def pin_cosmetic_column(
    column: UUID,
    data: ColumnPin,
    current: Annotated[tuple[User, UUID], Depends(integration_user_for_update)],
    service: Annotated[CosmeticColumnService, Depends(get_cosmetic_column_service)],
) -> None:
    await service.pin(current[1], column, data.pinned)


@router.post("/cosmetics/columns/{column}/options")
async def set_dictionary_options(
    column: UUID,
    data: IntegrationOptions,
    current: Annotated[tuple[User, UUID], Depends(integration_user_for_update)],
    service: Annotated[IntegrationColumnService, Depends(get_integration_column_service)],
) -> IntegrationOptionList:
    return await service.set_options(current[1], column, data.options)


@router.post("/cosmetics/columns/{column}/formula", status_code=204)
async def update_formula(
    column: UUID,
    data: IntegrationFormulaUpdate,
    current: Annotated[tuple[User, UUID], Depends(integration_user_for_update)],
    service: Annotated[IntegrationFormulaService, Depends(get_integration_formula_service)],
) -> None:
    await service.update(current[1], column, data.expression, data.revision)


@router.post("/cosmetics/formulas/validate")
async def validate_formula(
    data: IntegrationFormulaCheck,
    current: Annotated[tuple[User, UUID], Depends(integration_user)],
    service: Annotated[IntegrationFormulaService, Depends(get_integration_formula_service)],
) -> IntegrationFormulaValidation:
    return await service.validate(current[1], data)
