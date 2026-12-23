from uuid import UUID, uuid4

from core.exceptions import ClientError
from core.protocols.repositories import FolderRepositoryProtocol
from core.schemas.api import FolderInfo


class FolderService:
    def __init__(self, folders: FolderRepositoryProtocol) -> None:
        self._folders = folders

    @staticmethod
    def _name(value: str) -> str:
        name = value.strip()
        if not 1 <= len(name) <= 255 or "\x00" in name:
            raise ClientError("Укажите название папки длиной от 1 до 255 символов без нулевых символов")
        return name

    async def all(self, workspace: UUID) -> list[FolderInfo]:
        return await self._folders.all(workspace)

    async def create(self, workspace: UUID, name: str, parent: UUID | None) -> FolderInfo:
        data = FolderInfo(uuid=uuid4(), name=self._name(name), parent_uuid=parent)
        if parent is not None and not await self._folders.existing(workspace, {parent}):
            raise ClientError("Родительская папка не найдена")
        await self._folders.create(workspace, data)
        return data

    async def rename(self, workspace: UUID, folder_id: UUID, name: str) -> None:
        if not await self._folders.rename(workspace, folder_id, self._name(name)):
            raise ClientError("Папка не найдена")

    async def delete(self, workspace: UUID, uuids: list[UUID]) -> None:
        ids = set(uuids)
        if not ids:
            raise ClientError("Выберите папки для удаления")
        if await self._folders.existing(workspace, ids) != ids:
            raise ClientError("Не все выбранные папки найдены")
        if await self._folders.has_contents(workspace, ids):
            raise ClientError("Удалить можно только пустые папки")
        await self._folders.delete(workspace, ids)

    async def move(self, workspace: UUID, uuids: list[UUID], target: UUID | None) -> None:
        ids = set(uuids)
        if not ids:
            raise ClientError("Выберите папки для переноса")
        parents = await self._folders.parents(workspace)
        if not ids.issubset(parents):
            raise ClientError("Не все выбранные папки найдены")
        if target is not None and target not in parents:
            raise ClientError("Папка назначения не найдена")
        # Общие участки цепочек достаточно проверить один раз.
        checked: set[UUID] = set()
        for node in [target, *(parents[key] for key in ids)]:
            while node is not None and node not in checked:
                if node in ids:
                    raise ClientError("Проверьте вложенность выбранных папок и папки назначения")
                checked.add(node)
                node = parents[node]
        await self._folders.move(workspace, ids, target)
