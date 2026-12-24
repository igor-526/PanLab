from core.services import ColumnService, CosmeticReadService, FormulaService, RowService, WhoamiService

from .auth import get_token
from .repositories import get_backend, get_columns, get_cosmetics, get_formulas, get_rows
from .utils import get_formula_guide


def get_whoami() -> WhoamiService:
    return WhoamiService(get_backend(), get_token())


def get_cosmetic_read() -> CosmeticReadService:
    return CosmeticReadService(get_cosmetics(), get_token())


def get_row_service() -> RowService:
    return RowService(get_rows(), get_token())


def get_column_service() -> ColumnService:
    return ColumnService(get_columns(), get_token())


def get_formula_service() -> FormulaService:
    return FormulaService(get_formulas(), get_cosmetics(), get_formula_guide(), get_token())
