from uuid import UUID

from sqlalchemy import delete, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from core.schemas.api import ArticleDetail, ArticleInfo
from models import articles, folders


class ArticleRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def all(self, workspace: UUID) -> list[ArticleInfo]:
        query = (
            select(articles.c.uuid, articles.c.name, articles.c.parent_uuid)
            .where(articles.c.workspace_uuid == workspace)
            .order_by(articles.c.name, articles.c.uuid)
        )
        rows = (await self._session.execute(query)).mappings()
        return [ArticleInfo.model_validate(row) for row in rows]

    async def create(self, workspace: UUID, data: ArticleInfo) -> None:
        await self._session.execute(
            insert(articles).values(workspace_uuid=workspace, markdown="", **data.model_dump())
        )

    async def rename(self, workspace: UUID, article_id: UUID, name: str) -> bool:
        query = (
            update(articles)
            .where(articles.c.workspace_uuid == workspace, articles.c.uuid == article_id)
            .values(name=name)
            .returning(articles.c.uuid)
        )
        return (await self._session.scalar(query)) is not None

    async def existing(self, workspace: UUID, ids: set[UUID]) -> set[UUID]:
        query = select(articles.c.uuid).where(articles.c.workspace_uuid == workspace, articles.c.uuid.in_(ids))
        return set(await self._session.scalars(query))

    async def move(self, workspace: UUID, ids: set[UUID], target: UUID | None) -> None:
        await self._session.execute(
            update(articles)
            .where(articles.c.workspace_uuid == workspace, articles.c.uuid.in_(ids))
            .values(parent_uuid=target)
        )

    async def delete(self, workspace: UUID, ids: set[UUID]) -> None:
        await self._session.execute(
            delete(articles).where(articles.c.workspace_uuid == workspace, articles.c.uuid.in_(ids))
        )

    async def has_folder(self, workspace: UUID, folder_id: UUID) -> bool:
        query = select(folders.c.uuid).where(folders.c.workspace_uuid == workspace, folders.c.uuid == folder_id)
        return (await self._session.scalar(query)) is not None

    async def get(self, workspace: UUID, article_id: UUID) -> ArticleDetail | None:
        query = select(articles.c.uuid, articles.c.name, articles.c.parent_uuid, articles.c.markdown).where(
            articles.c.workspace_uuid == workspace, articles.c.uuid == article_id
        )
        row = (await self._session.execute(query)).mappings().one_or_none()
        return ArticleDetail.model_validate(row) if row is not None else None

    async def save(self, workspace: UUID, article_id: UUID, markdown: str) -> bool:
        query = (
            update(articles)
            .where(articles.c.workspace_uuid == workspace, articles.c.uuid == article_id)
            .values(markdown=markdown)
            .returning(articles.c.uuid)
        )
        return (await self._session.scalar(query)) is not None
