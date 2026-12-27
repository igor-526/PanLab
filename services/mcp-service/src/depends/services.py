from uuid import UUID

from core.services import (
    BatchService,
    ColumnService,
    CosmeticReadService,
    FilterPresetService,
    FormulaService,
    GuideService,
    RowService,
    WhoamiService,
)
from core.services.workspace_service import WorkspaceService

from .auth import get_token
from .repositories import (
    get_backend,
    get_batches,
    get_columns,
    get_cosmetics,
    get_filter_presets,
    get_formulas,
    get_rows,
    get_workspaces,
)
from .utils import get_guide_files


def get_whoami() -> WhoamiService:
    return WhoamiService(get_backend(), get_token())


def get_workspace_service() -> WorkspaceService:
    return WorkspaceService(get_workspaces(), get_token())


def get_cosmetic_read(workspace_uuid: UUID | None = None) -> CosmeticReadService:
    return CosmeticReadService(get_cosmetics(workspace_uuid), get_token())


def get_filter_preset_service(workspace_uuid: UUID | None = None) -> FilterPresetService:
    return FilterPresetService(get_filter_presets(workspace_uuid), get_token())


def get_row_service(workspace_uuid: UUID | None = None) -> RowService:
    return RowService(get_rows(workspace_uuid), get_token())


def get_column_service(workspace_uuid: UUID | None = None) -> ColumnService:
    return ColumnService(get_columns(workspace_uuid), get_token())


def get_formula_service(workspace_uuid: UUID | None = None) -> FormulaService:
    return FormulaService(get_formulas(workspace_uuid), get_cosmetics(workspace_uuid), get_token())


async def get_formula_write_service(workspace_uuid: UUID | None) -> FormulaService:
    """Фиксирует цель для проверки и записи формулы при смене основного пространства."""
    if workspace_uuid is None:
        workspace_uuid = (await get_whoami().whoami()).workspace_uuid
    return get_formula_service(workspace_uuid)


def get_guide_service() -> GuideService:
    return GuideService(get_guide_files())


def get_batch_service(workspace_uuid: UUID | None = None) -> BatchService:
    return BatchService(get_batches(workspace_uuid), get_cosmetics(workspace_uuid), get_token())
