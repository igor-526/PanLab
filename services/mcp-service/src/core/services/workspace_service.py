from uuid import UUID

from core.protocols.repositories.workspace_repository_protocol import WorkspaceRepositoryProtocol
from core.protocols.utils import TokenProtocol
from core.schemas import Done
from core.schemas.projections.workspace import Workspace, WorkspaceList


class WorkspaceService:
    """Передаёт операции с пространствами в backend от имени владельца токена."""

    def __init__(self, workspaces: WorkspaceRepositoryProtocol, token: TokenProtocol) -> None:
        self._workspaces = workspaces
        self._token = token

    async def list(self) -> WorkspaceList:
        return await self._workspaces.list(self._token.current())

    async def create(self, name: str) -> Workspace:
        return await self._workspaces.create(self._token.current(), name)

    async def update(self, workspace_uuid: UUID, name: str) -> Workspace:
        return await self._workspaces.update(self._token.current(), workspace_uuid, name)

    async def set_primary(self, workspace_uuid: UUID) -> Done:
        await self._workspaces.set_primary(self._token.current(), workspace_uuid)
        return Done(ok=True)

    async def delete(self, workspace_uuid: UUID, replacement_uuid: UUID | None) -> Done:
        await self._workspaces.delete(self._token.current(), workspace_uuid, replacement_uuid)
        return Done(ok=True)
