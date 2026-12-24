from core.protocols.repositories import BackendRepositoryProtocol, CosmeticRepositoryProtocol
from repositories.backend_repository import BackendRepository
from repositories.cosmetic_repository import CosmeticRepository

from .utils import get_http_client


def get_backend() -> BackendRepositoryProtocol:
    return BackendRepository(get_http_client())


def get_cosmetics() -> CosmeticRepositoryProtocol:
    return CosmeticRepository(get_http_client())
