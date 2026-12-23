from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

import seeds
from settings import SentrySettings, Settings
from utils.configure_sentry import configure_sentry
from utils.database import close_database


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncGenerator[None]:
    try:
        await seeds.run_seeding(seeds.SOURCES)
        yield
    finally:
        await close_database()


settings = Settings()
configure_sentry(SentrySettings(), settings.environment)
app = FastAPI(title=settings.app_title, lifespan=lifespan)


@app.get("/health", tags=["Health"])
async def health() -> dict[str, str]:
    return {"status": "ok"}
