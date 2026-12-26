from uuid import UUID

from core.schemas.api.workspace import WorkspaceName
from core.schemas.projections.workspace import Workspace, WorkspaceList

from .integration_client import IntegrationClient

ROOT = "/api/integrations/workspaces"


class WorkspaceRepository(IntegrationClient):
    """Управление личными пространствами через интеграционное API."""

    async def list(self, token: str) -> WorkspaceList:
        return self._parse(await self._send("GET", ROOT, token), WorkspaceList)

    async def create(self, token: str, name: str) -> Workspace:
        response = await self._send("POST", ROOT, token, WorkspaceName(name=name).model_dump_json())
        return self._parse(response, Workspace)

    async def update(self, token: str, workspace_uuid: UUID, name: str) -> Workspace:
        body = WorkspaceName(name=name).model_dump_json()
        response = await self._send("POST", f"{ROOT}/{workspace_uuid}", token, body)
        return self._parse(response, Workspace)

    async def set_primary(self, token: str, workspace_uuid: UUID) -> None:
        await self._send("POST", f"{ROOT}/{workspace_uuid}/primary", token)

    async def delete(self, token: str, workspace_uuid: UUID, replacement_uuid: UUID | None) -> None:
        params = {"replacement_uuid": str(replacement_uuid)} if replacement_uuid is not None else None
        await self._send("DELETE", f"{ROOT}/{workspace_uuid}", token, params=params)
