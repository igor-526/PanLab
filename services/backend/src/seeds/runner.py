import json
from collections.abc import Awaitable, Callable, Sequence
from pathlib import Path
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import Table
from sqlalchemy.ext.asyncio import AsyncSession

from utils.database import SessionFactory

from .storage import acquire_seeding_lock, upsert_many

type Seed = Callable[[AsyncSession], Awaitable[None]]


def json_seed(path: Path, model: type[BaseModel], table: Table) -> Seed:
    """Связывает JSON-источник с моделью валидации и таблицей."""

    async def apply(session: AsyncSession) -> None:
        await upsert_many(session, table, _read_entities(path, model))

    return apply


def _read_entities(path: Path, model: type[BaseModel]) -> list[BaseModel]:
    """Читает JSON-источник сущностей.

    UUID обязателен в каждой записи: сгенерированный при развёртывании id разошёлся бы между установками.
    """
    rows = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(rows, list):
        raise ValueError(f"{path.name}: требуется массив записей")
    entities: list[BaseModel] = []
    for index, row in enumerate(rows, start=1):
        raw_id = row.get("id") if isinstance(row, dict) else None
        try:
            if not isinstance(raw_id, str):
                raise ValueError
            seed_id = UUID(raw_id)
        except ValueError as exc:
            raise ValueError(f"{path.name}, запись {index}: требуется явный UUID в поле id") from exc
        entity = model.model_validate(row)
        if getattr(entity, "id", None) != seed_id:
            raise ValueError(f"{path.name}, запись {index}: id сущности не совпадает с UUID из JSON")
        entities.append(entity)
    return entities


async def run_seeding(
    sources: Sequence[Seed], *, session_factory: Callable[[], AsyncSession] = SessionFactory
) -> None:
    """Применяет все источники под одной транзакционной блокировкой."""
    if not sources:
        return
    async with session_factory() as session, session.begin():
        await acquire_seeding_lock(session)
        for source in sources:
            await source(session)
