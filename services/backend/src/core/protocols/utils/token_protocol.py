from typing import Literal, Protocol
from uuid import UUID


class TokenProtocol(Protocol):
    def issue(self, user_id: UUID, version: int) -> None: ...
    def read(self, purpose: Literal["access", "refresh"]) -> tuple[UUID, int]: ...
