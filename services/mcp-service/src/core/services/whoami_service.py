from core.protocols.repositories import BackendRepositoryProtocol
from core.protocols.utils import TokenProtocol
from core.schemas import Whoami


class WhoamiService:
    def __init__(self, backend: BackendRepositoryProtocol, token: TokenProtocol) -> None:
        self._backend = backend
        self._token = token

    async def whoami(self) -> Whoami:
        return await self._backend.me(self._token.current())
