from core.protocols.repositories import BackendRepositoryProtocol
from repositories.backend_repository import BackendRepository

from .utils import get_http_client


def get_backend() -> BackendRepositoryProtocol:
    return BackendRepository(get_http_client())
