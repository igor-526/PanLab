import logging
import re
from collections.abc import MutableMapping
from typing import Any

from starlette.types import ASGIApp, Receive, Scope, Send

from utils.token_context import request_token

logger = logging.getLogger("access")
PATH_TOKEN = re.compile(r"^/t/([^/]+)/mcp/?$")
MASKED_PATH = "/t/***/mcp"


def bearer_token(headers: list[tuple[bytes, bytes]]) -> str | None:
    for name, value in headers:
        if name.lower() == b"authorization":
            scheme, _, token = value.decode("latin-1").partition(" ")
            return token.strip() or None if scheme.lower() == "bearer" else None
    return None


class TokenMiddleware:
    """Достаёт токен из пути или заголовка Bearer и отдаёт один MCP-адрес /mcp.

    Токен помещается только в контекст запроса, путь в журнале маскируется.
    """

    def __init__(self, app: ASGIApp) -> None:
        self._app = app

    @staticmethod
    async def _reject(send: Send) -> None:
        body = '{"detail":"Токен интеграции не передан"}'.encode()
        headers = [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())]
        await send({"type": "http.response.start", "status": 401, "headers": headers})
        await send({"type": "http.response.body", "body": body})

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return
        path: str = scope["path"]
        match = PATH_TOKEN.match(path)
        token: str | None = None
        logged = path
        status = 0
        if match:
            token = match.group(1)
            logged = MASKED_PATH
            scope = {**scope, "path": "/mcp", "raw_path": b"/mcp"}
        elif path in {"/mcp", "/mcp/"}:
            token = bearer_token(scope["headers"])
        if (match or path in {"/mcp", "/mcp/"}) and not token:
            await self._reject(send)
            logger.info("%s %s 401", scope["method"], logged)
            return

        async def tracking_send(message: MutableMapping[str, Any]) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
            await send(message)  # type: ignore[arg-type]

        reset = request_token.set(token)
        try:
            await self._app(scope, receive, tracking_send)
        finally:
            request_token.reset(reset)
            logger.info("%s %s %s", scope["method"], logged, status)
