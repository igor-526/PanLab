from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel
from sqlalchemy import Table, false, func, null, or_, select, true
from sqlalchemy.dialects.postgresql import insert as postgresql_insert
from sqlalchemy.ext.asyncio import AsyncSession

UPSERT_SERVICE_COLUMNS = frozenset({"id", "created_at", "updated_at", "is_deleted", "deleted_at"})
SEEDING_LOCK_KEY = 7_310_014_216_513_020_014


async def acquire_seeding_lock(session: AsyncSession) -> None:
    """Берёт транзакционную advisory-блокировку: параллельные запуски сидирования идут по очереди."""
    await session.execute(select(func.pg_advisory_xact_lock(SEEDING_LOCK_KEY)))


async def upsert_many(session: AsyncSession, table: Table, items: Sequence[BaseModel]) -> None:
    """Пакетно вставляет строки и обновляет изменившиеся по `id`; строки вне набора не трогает.

    Мягко удалённая строка восстанавливается; неизменённая не перезаписывается, её `updated_at` остаётся прежним.
    """
    if not items:
        return
    columns = table.c
    now = datetime.now(UTC)
    soft_delete = "is_deleted" in columns and "deleted_at" in columns
    rows: list[dict[str, Any]] = []
    for item in items:
        row = {name: value for name, value in item.model_dump().items() if name in columns}
        if "updated_at" in columns:
            row["updated_at"] = now
        if soft_delete:
            row.update(is_deleted=False, deleted_at=None)
        rows.append(row)
    data_names = [name for name in rows[0] if name not in UPSERT_SERVICE_COLUMNS]
    stmt = postgresql_insert(table).values(rows)
    changed = [columns[name].is_distinct_from(stmt.excluded[name]) for name in data_names]
    values: dict[str, Any] = {name: stmt.excluded[name] for name in data_names}
    if "updated_at" in columns:
        values["updated_at"] = stmt.excluded.updated_at
    if soft_delete:
        changed.append(columns.is_deleted == true())
        values.update(is_deleted=false(), deleted_at=null())
    if changed:
        stmt = stmt.on_conflict_do_update(index_elements=[columns.id], set_=values, where=or_(*changed))
    else:
        stmt = stmt.on_conflict_do_nothing(index_elements=[columns.id])
    await session.execute(stmt)
