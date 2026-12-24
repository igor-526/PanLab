from core.services import CosmeticReadService, WhoamiService

from .auth import get_token
from .repositories import get_backend, get_cosmetics


def get_whoami() -> WhoamiService:
    return WhoamiService(get_backend(), get_token())


def get_cosmetic_read() -> CosmeticReadService:
    return CosmeticReadService(get_cosmetics(), get_token())
