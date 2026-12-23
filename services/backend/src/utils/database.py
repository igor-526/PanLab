from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine

from settings import DatabaseSettings

_engine: AsyncEngine | None = None


def SessionFactory() -> AsyncSession:
    global _engine
    if _engine is None:
        _engine = create_async_engine(DatabaseSettings().database_url, pool_pre_ping=True, hide_parameters=True)
    return AsyncSession(_engine, expire_on_commit=False, autoflush=False)


async def close_database() -> None:
    global _engine
    if _engine is not None:
        await _engine.dispose()
        _engine = None


async def get_session() -> AsyncGenerator[AsyncSession]:
    async with SessionFactory() as session, session.begin():
        yield session
