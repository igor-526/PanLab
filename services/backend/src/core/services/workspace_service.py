from uuid import UUID

from core.entities import Workspace
from core.exceptions import ClientError
from core.protocols.repositories import WorkspaceRepositoryProtocol
from core.schemas.api import WorkspaceInfo, WorkspaceList


class WorkspaceService:
    """Управляет пространствами. Изменения выполняются под блокировкой аккаунта."""

    def __init__(self, workspaces: WorkspaceRepositoryProtocol) -> None:
        self._workspaces = workspaces

    @staticmethod
    def _name(value: str) -> str:
        name = value.strip()
        if not 1 <= len(name) <= 100 or "\x00" in name:
            raise ClientError("Укажите название воркспейса длиной от 1 до 100 символов без нулевых символов")
        return name

    async def list(self, user_uuid: UUID) -> WorkspaceList:
        return WorkspaceList(workspaces=await self._workspaces.all(user_uuid))

    async def create(self, user_uuid: UUID, name: str) -> WorkspaceInfo:
        workspace = Workspace(user_uuid=user_uuid, name=self._name(name))
        await self._workspaces.create(workspace)
        return WorkspaceInfo(uuid=workspace.id, name=workspace.name, is_primary=workspace.is_primary)

    async def rename(self, user_uuid: UUID, workspace_uuid: UUID, name: str) -> WorkspaceInfo:
        workspace = await self._workspaces.rename(user_uuid, workspace_uuid, self._name(name))
        if workspace is None:
            raise ClientError("Воркспейс недоступен")
        return workspace

    async def _get(self, user_uuid: UUID, workspace_uuid: UUID) -> WorkspaceInfo:
        workspace = await self._workspaces.get(user_uuid, workspace_uuid)
        if workspace is None:
            raise ClientError("Воркспейс недоступен")
        return workspace

    async def set_primary(self, user_uuid: UUID, workspace_uuid: UUID) -> None:
        workspace = await self._get(user_uuid, workspace_uuid)
        if not workspace.is_primary:
            await self._workspaces.set_primary(user_uuid, workspace_uuid)

    async def delete(self, user_uuid: UUID, workspace_uuid: UUID, replacement_uuid: UUID | None) -> None:
        owned = {item.uuid: item for item in await self._workspaces.all(user_uuid)}
        workspace = owned.get(workspace_uuid)
        if workspace is None:
            raise ClientError("Воркспейс недоступен")
        if len(owned) == 1:
            raise ClientError("Последний воркспейс удалить нельзя")
        if workspace.is_primary:
            if replacement_uuid is None or replacement_uuid == workspace_uuid or replacement_uuid not in owned:
                raise ClientError("Выберите другой свой воркспейс, чтобы назначить его основным")
            await self._workspaces.set_primary(user_uuid, replacement_uuid)
        await self._workspaces.delete(user_uuid, workspace_uuid)

    async def resolve(
        self,
        user_uuid: UUID,
        primary_uuid: UUID,
        workspace_uuid: UUID | None,
        *,
        require_explicit_for_multiple: bool = False,
    ) -> UUID:
        if workspace_uuid is not None:
            return (await self._get(user_uuid, workspace_uuid)).uuid
        if require_explicit_for_multiple and len(await self._workspaces.all(user_uuid)) > 1:
            raise ClientError("Укажите UUID воркспейса для записи")
        return primary_uuid
