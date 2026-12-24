from core.services import WhoamiService

from .auth import get_token
from .repositories import get_backend


def get_whoami() -> WhoamiService:
    return WhoamiService(get_backend(), get_token())
