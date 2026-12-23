import json
from collections.abc import AsyncGenerator
from pathlib import Path
from uuid import UUID

import pytest
from pydantic import BaseModel, Field
from sqlalchemy import Column, MetaData, String, Table, Uuid, event, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from seeds import json_seed, run_seeding
from settings import DatabaseSettings
from utils import database


class Item(BaseModel):
    """Тестовая запись для проверки обновления по UUID."""

    id: UUID = Field(default=..., description="Идентификатор записи")
    label: str = Field(default=..., description="Отображаемое имя")


items = Table("items", MetaData(), Column("id", Uuid, primary_key=True), Column("label", String(40)))


@pytest.fixture
async def sessions() -> AsyncGenerator[tuple[async_sessionmaker[AsyncSession], list[str]]]:
    engine = create_async_engine("sqlite+aiosqlite://")
    calls: list[str] = []

    @event.listens_for(engine.sync_engine, "connect")
    def register_lock(connection, record):
        connection.create_function("pg_advisory_xact_lock", 1, lambda key: calls.append("lock"))

    @event.listens_for(engine.sync_engine, "before_cursor_execute")
    def record_insert(connection, cursor, statement, parameters, context, many):
        if statement.startswith("INSERT"):
            calls.append("insert")

    try:
        async with engine.begin() as connection:
            await connection.run_sync(items.create)
        yield async_sessionmaker(engine), calls
    finally:
        await engine.dispose()


async def test_seed(sessions, tmp_path: Path) -> None:
    factory, calls = sessions
    path = tmp_path / "items.json"
    source = json_seed(path, Item, items)
    for label in ("А", "А", "Б"):
        path.write_text(json.dumps([{"id": str(UUID(int=1)), "label": label}]))
        await run_seeding([source], session_factory=factory)
    assert calls == ["lock", "insert"] * 3
    async with factory() as session:
        assert (await session.execute(select(items))).all() == [(UUID(int=1), "Б")]


@pytest.mark.parametrize("bad", ["[{}]", '[{"id":"bad"}]', "{}"])
async def test_rollback(sessions, tmp_path: Path, bad: str) -> None:
    factory, calls = sessions
    first = tmp_path / "first.json"
    first.write_text(json.dumps([{"id": str(UUID(int=1)), "label": "А"}]))
    second = tmp_path / "second.json"
    second.write_text(bad)
    with pytest.raises(ValueError, match="second.json"):
        await run_seeding([json_seed(first, Item, items), json_seed(second, Item, items)], session_factory=factory)
    assert calls == ["lock", "insert"]
    async with factory() as session:
        assert (await session.execute(select(items))).all() == []


async def test_session_lifecycle(monkeypatch: pytest.MonkeyPatch) -> None:
    for key, value in {
        "POSTGRES_PASSWORD": "sample@#",
        "POSTGRES_HOST": "db",
        "POSTGRES_USER": "app",
        "POSTGRES_DB": "panlab",
        "POSTGRES_PORT": "5432",
    }.items():
        monkeypatch.setenv(key, value)
    assert DatabaseSettings().database_url.password == "sample@#"
    engine = create_async_engine("sqlite+aiosqlite://")
    monkeypatch.setattr(database, "create_async_engine", lambda *args, **kwargs: engine)
    async with database.SessionFactory() as session:
        assert session.bind is engine
    await database.close_database()
    assert database._engine is None
