from datetime import UTC
from uuid import UUID

from email_validator import EmailNotValidError, validate_email

from core.entities import User
from core.exceptions import ClientError, UnauthorizedError
from core.protocols.repositories import UserRepositoryProtocol
from core.protocols.utils import PasswordProtocol
from core.schemas.api import Profile, ProfileUpdate


class ProfileService:
    def __init__(self, users: UserRepositoryProtocol, passwords: PasswordProtocol) -> None:
        self._users = users
        self._passwords = passwords

    @staticmethod
    def email(value: str | None) -> str:
        try:
            address = validate_email(
                (value or "").strip().lower(), check_deliverability=False, allow_display_name=False
            )
        except EmailNotValidError as exc:
            raise ClientError("Некорректный адрес электронной почты") from exc
        return address.normalized.lower()

    @staticmethod
    def name(value: str | None) -> str:
        if not value or not 1 <= len(value.strip()) <= 100:
            raise ClientError("Укажите от 1 до 100 символов в каждом заполненном поле ФИО")
        return value.strip()

    @staticmethod
    def view(user: User, workspace_uuid: UUID) -> Profile:
        return Profile(
            uuid=user.id,
            email=user.email,
            first_name=user.first_name,
            last_name=user.last_name,
            middle_name=user.middle_name,
            workspace_uuid=workspace_uuid,
            created_at=user.created_at.astimezone(UTC),
        )

    async def update(self, user: User, workspace_uuid: UUID, data: ProfileUpdate) -> Profile:
        fields = data.model_fields_set
        if not fields - {"current_password"}:
            raise ClientError("Не указаны данные для изменения")
        if "email" in fields:
            address = self.email(data.email)
            if address != user.email:
                if data.current_password is None:
                    raise ClientError("Для изменения электронной почты необходимо указать текущий пароль")
                if not await self._passwords.verify(data.current_password, user.password_hash):
                    raise UnauthorizedError("Неверный текущий пароль")
                user.email = address
        if "first_name" in fields:
            user.first_name = self.name(data.first_name)
        if "last_name" in fields:
            user.last_name = self.name(data.last_name)
        if "middle_name" in fields:
            user.middle_name = None if data.middle_name is None else self.name(data.middle_name)
        await self._users.update_profile(user)
        return self.view(user, workspace_uuid)
