import logging
from traceback import extract_tb
from typing import Any, Never

from fastapi import FastAPI, Request, Response
from starlette.datastructures import Headers
from starlette.exceptions import HTTPException
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.middleware.cors import CORSMiddleware
from starlette.responses import JSONResponse

from core.exceptions import ClientError, FilterPresetNotFoundError, UnauthorizedError
from core.schemas.api import ErrorResponse

logger = logging.getLogger(__name__)
PRESET_NOT_FOUND: dict[int | str, dict[str, Any]] = {
    404: {"model": ErrorResponse, "description": "Пресет недоступен в выбранном воркспейсе"}
}


class Application(FastAPI):
    """Заменяет автоматический ответ валидатора общим контрактом приложения."""

    def openapi(self) -> dict[str, Any]:
        if self.openapi_schema is None:
            schema = super().openapi()
            for path in schema["paths"].values():
                for operation in path.values():
                    operation["responses"].pop("422", None)
            schemas = schema["components"]["schemas"]
            schemas.pop("HTTPValidationError", None)
            schemas.pop("ValidationError", None)
        return super().openapi()


def error_response(error: ClientError) -> JSONResponse:
    if isinstance(error, FilterPresetNotFoundError):
        status = 404
    else:
        status = 401 if isinstance(error, UnauthorizedError) else 400
    return JSONResponse(ErrorResponse(detail=error.detail).model_dump(), status_code=status)


async def validation_error(request: Request, exc: Exception) -> Never:
    raise ClientError("Проверьте формат и полноту данных запроса") from exc


async def http_error(request: Request, exc: Exception) -> Never:
    if not isinstance(exc, HTTPException) or exc.status_code >= 500:
        raise exc
    if exc.status_code == 401:
        raise UnauthorizedError("Пользователь не авторизован") from exc
    messages = {404: "Ресурс не найден", 405: "Метод запроса не поддерживается"}
    raise ClientError(messages.get(exc.status_code, "Некорректный запрос")) from exc


class BrowserCorsMiddleware(CORSMiddleware):
    """Стандартный CORS с единым JSON вместо текстовой ошибки preflight."""

    def preflight_response(self, request_headers: Headers) -> Response:
        response = super().preflight_response(request_headers)
        if response.status_code == 400:
            return error_response(ClientError("Запрос из этого источника запрещён"))
        return response


def check_origin(request: Request) -> None:
    if request.method in {"GET", "HEAD", "OPTIONS"}:
        return
    origins = request.headers.getlist("origin")
    if not origins:
        if request.headers.get("sec-fetch-site") != "cross-site":
            return
    elif len(origins) == 1:
        origin = origins[0]
        own_origin = f"{request.url.scheme}://{request.url.netloc}"
        if origin == own_origin or origin in request.app.state.settings.cors_origins:
            return
    raise ClientError("Запрос из этого источника запрещён")


class HttpContractMiddleware(BaseHTTPMiddleware):
    """Проверяет источник до обработки запроса и скрывает детали сбоев от клиента."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        try:
            check_origin(request)
            response = await call_next(request)
            if response.status_code == 401:
                raise UnauthorizedError("Пользователь не авторизован")
            if response.status_code not in {200, 204}:
                raise RuntimeError("Недопустимый код ответа")
            return response
        except ClientError as error:
            return error_response(error)
        except Exception as error:
            # Текст исключения и локальные переменные могут содержать SQL, пароли и JWT.
            frames = [(f.filename, f.lineno, f.name) for f in extract_tb(error.__traceback__)]
            logger.error("Внутренняя ошибка %s, стек %s", type(error).__name__, frames)
            return error_response(ClientError("Произошла внутренняя ошибка. Попробуйте позже"))
