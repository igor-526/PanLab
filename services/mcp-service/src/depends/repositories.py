from uuid import UUID

from core.protocols.repositories import (
    BackendRepositoryProtocol,
    BatchRepositoryProtocol,
    ColumnRepositoryProtocol,
    CosmeticRepositoryProtocol,
    FilterPresetRepositoryProtocol,
    FormulaRepositoryProtocol,
    RowRepositoryProtocol,
)
from core.protocols.repositories.workspace_repository_protocol import WorkspaceRepositoryProtocol
from repositories.backend_repository import BackendRepository
from repositories.batch_repository import BatchRepository
from repositories.column_repository import ColumnRepository
from repositories.cosmetic_repository import CosmeticRepository
from repositories.filter_preset_repository import FilterPresetRepository
from repositories.formula_repository import FormulaRepository
from repositories.row_repository import RowRepository
from repositories.workspace_repository import WorkspaceRepository

from .utils import get_http_client


def get_backend() -> BackendRepositoryProtocol:
    return BackendRepository(get_http_client())


def get_workspaces() -> WorkspaceRepositoryProtocol:
    return WorkspaceRepository(get_http_client())


def get_cosmetics(workspace_uuid: UUID | None = None) -> CosmeticRepositoryProtocol:
    return CosmeticRepository(get_http_client(), workspace_uuid)


def get_rows(workspace_uuid: UUID | None = None) -> RowRepositoryProtocol:
    return RowRepository(get_http_client(), workspace_uuid)


def get_columns(workspace_uuid: UUID | None = None) -> ColumnRepositoryProtocol:
    return ColumnRepository(get_http_client(), workspace_uuid)


def get_filter_presets(workspace_uuid: UUID | None = None) -> FilterPresetRepositoryProtocol:
    return FilterPresetRepository(get_http_client(), workspace_uuid)


def get_formulas(workspace_uuid: UUID | None = None) -> FormulaRepositoryProtocol:
    return FormulaRepository(get_http_client(), workspace_uuid)


def get_batches(workspace_uuid: UUID | None = None) -> BatchRepositoryProtocol:
    return BatchRepository(get_http_client(), workspace_uuid)
