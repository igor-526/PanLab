from datetime import UTC
from uuid import UUID

from sqlalchemy import Select, insert, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from core.entities import User
from core.exceptions import ClientError
from models import users, workspaces


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    @staticmethod
    def _profile_values(user: User) -> dict[str, str | None]:
        return dict(
            email=user.email, first_name=user.first_name, last_name=user.last_name, middle_name=user.middle_name
        )

    @staticmethod
    def _check_duplicate(exc: IntegrityError) -> None:
        # asyncpg сохраняет имя ограничения в исходном исключении драйвера.
        cause = getattr(exc.orig, "__cause__", None)
        if (
            getattr(cause, "constraint_name", None) == "users_email_key"
            or str(exc.orig) == "UNIQUE constraint failed: users.email"
        ):
            raise ClientError("Пользователь с такой электронной почтой уже существует") from exc

    async def create(self, user: User) -> int:
        stmt = (
            insert(users)
            .values(
                **self._profile_values(user),
                uuid=user.id,
                password_hash=user.password_hash.get_secret_value(),
                is_active=user.is_active,
                token_version=user.token_version,
                created_at=user.created_at,
            )
            .returning(users.c.id)
        )
        try:
            return (await self._session.execute(stmt)).scalar_one()
        except IntegrityError as exc:
            self._check_duplicate(exc)
            raise

    async def _load(self, query: Select) -> tuple[User, UUID] | None:
        row = (await self._session.execute(query)).mappings().one_or_none()
        if row is None:
            return None
        created_at = row["created_at"]
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=UTC)
        user = User.model_validate({**row, "id": row["uuid"], "created_at": created_at})
        return user, row["workspace_uuid"]

    @staticmethod
    def _account() -> Select:
        return select(users, workspaces.c.uuid.label("workspace_uuid")).join(workspaces)

    async def by_email(self, email: str) -> tuple[User, UUID] | None:
        return await self._load(self._account().where(users.c.email == email))

    async def by_uuid(self, user_id: UUID, *, lock: bool = False) -> tuple[User, UUID] | None:
        query = self._account().where(users.c.uuid == user_id)
        # При изменении профиля или пароля проверка версии и запись идут под одной блокировкой.
        if lock:
            query = query.with_for_update(of=users)
        return await self._load(query)

    async def update_profile(self, user: User) -> None:
        try:
            await self._session.execute(
                update(users).where(users.c.uuid == user.id).values(**self._profile_values(user))
            )
        except IntegrityError as exc:
            self._check_duplicate(exc)
            raise

    async def update_password(self, user: User) -> None:
        await self._session.execute(
            update(users)
            .where(users.c.uuid == user.id)
            .values(password_hash=user.password_hash.get_secret_value(), token_version=user.token_version)
        )
