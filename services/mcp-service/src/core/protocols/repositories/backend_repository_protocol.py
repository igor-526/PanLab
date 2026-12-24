from typing import Protocol

from core.schemas import Whoami


class BackendRepositoryProtocol(Protocol):
    async def me(self, token: str) -> Whoami: ...
