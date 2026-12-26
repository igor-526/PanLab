from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException

import seeds
from api.articles import router as articles_router
from api.auth import router
from api.cosmetics import router as cosmetics_router
from api.folders import router as folders_router
from api.http_errors import Application, BrowserCorsMiddleware, HttpContractMiddleware, http_error, validation_error
from api.integrations import router as integrations_router
from api.workspaces import integration_router as integration_workspaces_router
from api.workspaces import router as workspaces_router
from core.schemas.api import ErrorResponse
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
app = Application(
    title=settings.app_title,
    lifespan=lifespan,
    redirect_slashes=False,
    responses={400: {"model": ErrorResponse, "description": "Ошибка запроса"}},
    exception_handlers={RequestValidationError: validation_error, HTTPException: http_error},
)
app.state.settings = settings
app.add_middleware(HttpContractMiddleware)
app.add_middleware(
    BrowserCorsMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type"],
)
app.include_router(router)
app.include_router(integrations_router)
app.include_router(integration_workspaces_router)
app.include_router(workspaces_router)
app.include_router(cosmetics_router)
app.include_router(articles_router)
app.include_router(folders_router)


@app.get("/health", tags=["Health"])
async def health() -> dict[str, str]:
    return {"status": "ok"}
