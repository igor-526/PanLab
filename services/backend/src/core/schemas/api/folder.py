from uuid import UUID

from pydantic import ConfigDict, Field

from core.schemas.baseschema import BaseSchema


class FolderName(BaseSchema):
    """Имя папки при переименовании."""

    model_config = ConfigDict(extra="forbid")
    name: str = Field(default=..., description="Название папки в дереве, от 1 до 255 символов без крайних пробелов")


class FolderCreate(FolderName):
    """Создание папки на указанном уровне дерева."""

    parent_uuid: UUID | None = Field(default=..., description="UUID родительской папки, null в корне")


class FolderInfo(FolderCreate):
    """Данные папки для построения дерева."""

    uuid: UUID = Field(default=..., description="Постоянный идентификатор папки")


class FolderSelection(BaseSchema):
    """Выбор папок для пакетной команды."""

    model_config = ConfigDict(extra="forbid")
    uuids: list[UUID] = Field(default=..., description="Идентификаторы одной или нескольких папок")


class FolderMove(FolderSelection):
    """Перенос выбранных папок в другое место дерева."""

    target_folder_uuid: UUID | None = Field(
        default=..., description="UUID папки назначения, null для переноса в корень"
    )
