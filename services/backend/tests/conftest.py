import os
from collections.abc import AsyncGenerator
from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from models import metadata
from utils import database
from utils.passwords import Passwords

# Приложение настраивает SDK уже при импорте модулей тестов.
for name in list(os.environ):
    if name.startswith("SENTRY_") or name in {"APP_TITLE", "ENVIRONMENT"}:
        del os.environ[name]

for name in (
    "CORS_ORIGINS",
    "REGISTRATION_ENABLED",
    "DEBUG",
    "JWT_ALGORITHM",
    "ACCESS_TOKEN_EXPIRE_MINUTES",
    "REFRESH_TOKEN_EXPIRE_DAYS",
):
    os.environ.pop(name, None)
os.environ["JWT_SECRET_KEY"] = "unit-test-only-" * 4


@pytest.fixture
async def db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> AsyncGenerator[AsyncEngine]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path}/auth.sqlite")
    async with engine.begin() as conn:
        await conn.run_sync(metadata.create_all)
    monkeypatch.setattr(database, "_engine", engine)
    monkeypatch.setattr(Passwords, "iterations", 1000)
    try:
        yield engine
    finally:
        await engine.dispose()
