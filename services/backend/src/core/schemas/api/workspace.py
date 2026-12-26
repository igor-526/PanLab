from uuid import UUID

from pydantic import Field

from ..baseschema import BaseSchema


class WorkspaceName(BaseSchema):
    """Название для создания или переименования пространства."""

    name: str = Field(default=..., description="Название длиной от 1 до 100 символов после удаления внешних пробелов")


class WorkspaceInfo(WorkspaceName):
    """Пространство в списке аккаунта."""

    uuid: UUID = Field(default=..., description="Идентификатор пространства для запросов таблицы")
    is_primary: bool = Field(default=..., description="Пространство используется по умолчанию")


class WorkspaceList(BaseSchema):
    """Все пространства аккаунта."""

    workspaces: list[WorkspaceInfo] = Field(default=..., description="Собственные пространства пользователя")
