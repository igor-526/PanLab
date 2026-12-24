from core.protocols.utils import TokenProtocol
from utils.request_token import RequestToken


def get_token() -> TokenProtocol:
    """Токен текущего запроса, заполненный ASGI-middleware."""
    return RequestToken()
