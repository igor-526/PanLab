from core.protocols.repositories import (
    BackendRepositoryProtocol,
    BatchRepositoryProtocol,
    ColumnRepositoryProtocol,
    CosmeticRepositoryProtocol,
    FormulaRepositoryProtocol,
    RowRepositoryProtocol,
)
from repositories.backend_repository import BackendRepository
from repositories.batch_repository import BatchRepository
from repositories.column_repository import ColumnRepository
from repositories.cosmetic_repository import CosmeticRepository
from repositories.formula_repository import FormulaRepository
from repositories.row_repository import RowRepository

from .utils import get_http_client


def get_backend() -> BackendRepositoryProtocol:
    return BackendRepository(get_http_client())


def get_cosmetics() -> CosmeticRepositoryProtocol:
    return CosmeticRepository(get_http_client())


def get_rows() -> RowRepositoryProtocol:
    return RowRepository(get_http_client())


def get_columns() -> ColumnRepositoryProtocol:
    return ColumnRepository(get_http_client())


def get_formulas() -> FormulaRepositoryProtocol:
    return FormulaRepository(get_http_client())


def get_batches() -> BatchRepositoryProtocol:
    return BatchRepository(get_http_client())
