from uuid import UUID

from pydantic import ConfigDict, Field

from core.schemas.baseschema import BaseSchema


class ArticleName(BaseSchema):
    """Имя статьи при переименовании."""

    model_config = ConfigDict(extra="forbid")
    name: str = Field(default=..., description="Название статьи в дереве, от 1 до 255 символов без крайних пробелов")


class ArticleCreate(ArticleName):
    """Создание статьи на указанном уровне дерева."""

    parent_uuid: UUID | None = Field(default=..., description="UUID родительской папки, null в корне")


class ArticleInfo(ArticleCreate):
    """Данные статьи для построения дерева."""

    uuid: UUID = Field(default=..., description="Постоянный идентификатор статьи")


class ArticleSelection(BaseSchema):
    """Выбор статей для пакетной команды."""

    model_config = ConfigDict(extra="forbid")
    uuids: list[UUID] = Field(default=..., description="Идентификаторы одной или нескольких статей")


class ArticleMove(ArticleSelection):
    """Перенос выбранных статей в другое место дерева."""

    target_folder_uuid: UUID | None = Field(
        default=..., description="UUID папки назначения, null для переноса в корень"
    )


class ArticleSave(BaseSchema):
    """Изменение текста без переименования и перемещения статьи."""

    model_config = ConfigDict(extra="forbid")
    markdown: str = Field(
        default=..., description="Полный текст Markdown, до 1 000 000 символов, допускается пустая строка"
    )


class ArticleDetail(ArticleInfo, ArticleSave):
    """Открытая статья с текстом и расположением в дереве."""
