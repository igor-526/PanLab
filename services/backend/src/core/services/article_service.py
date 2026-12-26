from uuid import UUID, uuid4

from core.exceptions import ClientError
from core.protocols.repositories import ArticleRepositoryProtocol
from core.schemas.api import ArticleDetail, ArticleInfo


class ArticleService:
    def __init__(self, articles: ArticleRepositoryProtocol) -> None:
        self._articles = articles

    @staticmethod
    def _name(value: str) -> str:
        name = value.strip()
        if not 1 <= len(name) <= 255 or "\x00" in name:
            raise ClientError("Укажите название статьи длиной от 1 до 255 символов без нулевых символов")
        return name

    async def all(self, user_uuid: UUID) -> list[ArticleInfo]:
        return await self._articles.all(user_uuid)

    async def create(self, user_uuid: UUID, name: str, parent: UUID | None) -> ArticleInfo:
        data = ArticleInfo(uuid=uuid4(), name=self._name(name), parent_uuid=parent)
        await self._check_target(user_uuid, parent)
        await self._articles.create(user_uuid, data)
        return data

    async def rename(self, user_uuid: UUID, article_id: UUID, name: str) -> None:
        if not await self._articles.rename(user_uuid, article_id, self._name(name)):
            raise ClientError("Статья не найдена")

    async def delete(self, user_uuid: UUID, uuids: list[UUID]) -> None:
        ids = set(uuids)
        if not ids:
            raise ClientError("Выберите статьи для удаления")
        if await self._articles.existing(user_uuid, ids) != ids:
            raise ClientError("Не все выбранные статьи найдены")
        await self._articles.delete(user_uuid, ids)

    async def move(self, user_uuid: UUID, uuids: list[UUID], target: UUID | None) -> None:
        ids = set(uuids)
        if not ids:
            raise ClientError("Выберите статьи для переноса")
        if await self._articles.existing(user_uuid, ids) != ids:
            raise ClientError("Не все выбранные статьи найдены")
        await self._check_target(user_uuid, target)
        await self._articles.move(user_uuid, ids, target)

    async def _check_target(self, user_uuid: UUID, target: UUID | None) -> None:
        if target is not None and not await self._articles.has_folder(user_uuid, target):
            raise ClientError("Папка назначения не найдена")

    async def get(self, user_uuid: UUID, article_id: UUID) -> ArticleDetail:
        article = await self._articles.get(user_uuid, article_id)
        if article is None:
            raise ClientError("Статья не найдена")
        return article

    async def save(self, user_uuid: UUID, article_id: UUID, markdown: str) -> None:
        if len(markdown) > 1_000_000 or "\x00" in markdown:
            raise ClientError("Допустимо до 1 000 000 символов без нулевых символов")
        if not await self._articles.save(user_uuid, article_id, markdown):
            raise ClientError("Статья не найдена")
