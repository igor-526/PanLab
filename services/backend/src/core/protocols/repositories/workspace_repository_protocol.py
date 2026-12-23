from typing import Protocol

from core.entities import Workspace


class WorkspaceRepositoryProtocol(Protocol):
    async def create(self, workspace: Workspace) -> None: ...
