import json
import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from unittest.mock import patch

import httpx2
import pytest
from mcp import Client
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import ValidationError

import depends.repositories as repositories
import main
from api.http import TokenMiddleware, bearer_token
from api.tools import tool_errors
from core.exceptions import ClientError, UnauthorizedError
from core.services import WhoamiService
from depends import utils
from repositories.backend_repository import BackendRepository
from settings import SentrySettings, Settings
from utils.configure_sentry import configure_sentry, scrub_event
from utils.request_token import RequestToken
from utils.token_context import request_token

TOKEN = "pl_" + "a" * 43
PROFILE = {
    "uuid": "6f1c1c1e-0000-4000-8000-000000000001",
    "email": "ivan@example.com",
    "first_name": "Иван",
    "last_name": "Иванов",
    "middle_name": None,
    "workspace_uuid": "6f1c1c1e-0000-4000-8000-000000000002",
    "created_at": "2026-12-24T10:00:00Z",
}


def backend_client(handler) -> httpx2.AsyncClient:
    return httpx2.AsyncClient(base_url="http://backend.test", transport=httpx2.MockTransport(handler))


def ok_handler(request: httpx2.Request) -> httpx2.Response:
    assert request.url.path == "/api/integrations/me"
    if request.headers.get("X-Integration-Token") == TOKEN:
        return httpx2.Response(200, json=PROFILE)
    return httpx2.Response(401, json={"detail": "x"})


class Harness:
    """In-process клиент к приложению. Backend подменён MockTransport, сеть не используется."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.state = {"handler": ok_handler}
        self.backend = backend_client(lambda request: self.state["handler"](request))
        monkeypatch.setattr(repositories, "get_http_client", lambda: self.backend)
        self.starlette = main.build_starlette(main.build_mcp())
        transport = httpx2.ASGITransport(app=TokenMiddleware(self.starlette))
        self.client = httpx2.AsyncClient(transport=transport, base_url="http://mcp.test")

    async def post(self, path: str, body: dict, headers: dict | None = None) -> httpx2.Response:
        return await self.client.post(path, json=body, headers={**HEADERS, **(headers or {})})

    async def get(self, path: str) -> httpx2.Response:
        return await self.client.get(path)


@asynccontextmanager
async def running(monkeypatch: pytest.MonkeyPatch) -> AsyncGenerator[Harness]:
    harness = Harness(monkeypatch)
    # ASGITransport не запускает lifespan, а менеджер MCP требует его task group.
    async with harness.starlette.router.lifespan_context(harness.starlette):
        yield harness
    await harness.client.aclose()
    await harness.backend.aclose()


def rpc(method: str, params: dict | None = None) -> dict:
    return {"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}


HEADERS = {"accept": "application/json, text/event-stream", "content-type": "application/json"}


async def call(http: Harness, path: str, body: dict, headers: dict | None = None) -> httpx2.Response:
    return await http.post(path, body, headers)


def tool_call() -> dict:
    return rpc("tools/call", {"name": "whoami", "arguments": {}})


async def test_health(monkeypatch) -> None:
    async with running(monkeypatch) as http:
        result = await http.get("/health")
        assert result.status_code == 200 and result.json() == {"status": "ok"}


@pytest.mark.parametrize(
    ("path", "headers"),
    [(f"/t/{TOKEN}/mcp", {}), ("/mcp", {"Authorization": f"Bearer {TOKEN}"})],
)
async def test_tool_by_both_routes(monkeypatch, path, headers) -> None:
    async with running(monkeypatch) as http:
        listed = await call(http, path, rpc("tools/list"), headers)
        assert listed.status_code == 200, listed.text
        tools = listed.json()["result"]["tools"]
        assert "whoami" in [t["name"] for t in tools]
        assert tools[0]["annotations"]["readOnlyHint"] is True
        assert tools[0]["description"].isascii()
        result = await call(http, path, tool_call(), headers)
        payload = result.json()["result"]
        assert not payload.get("isError")
        assert json.loads(payload["content"][0]["text"])["email"] == "ivan@example.com"


async def test_missing_or_bad_token(monkeypatch) -> None:
    async with running(monkeypatch) as http:
        for path, headers in (
            ("/mcp", {}),
            ("/mcp", {"Authorization": "Basic abc"}),
            ("/mcp", {"Authorization": "Bearer "}),
        ):
            result = await call(http, path, tool_call(), headers)
            assert result.status_code == 401 and set(result.json()) == {"detail"}
        result = await call(http, "/t/pl_wrong/mcp", tool_call())
        payload = result.json()["result"]
        assert payload["isError"] is True and "недействителен" in payload["content"][0]["text"]


async def test_reissue_without_restart(monkeypatch) -> None:
    async with running(monkeypatch) as http:
        new = "pl_" + "b" * 43
        http.state["handler"] = lambda request: (
            httpx2.Response(200, json=PROFILE)
            if request.headers["X-Integration-Token"] == new
            else httpx2.Response(401, json={"detail": "x"})
        )
        assert (await call(http, f"/t/{TOKEN}/mcp", tool_call())).json()["result"]["isError"] is True
        assert not (await call(http, f"/t/{new}/mcp", tool_call())).json()["result"].get("isError")


async def test_backend_400_text(monkeypatch) -> None:
    async with running(monkeypatch) as http:
        http.state["handler"] = lambda request: httpx2.Response(400, json={"detail": "Проверьте запрос"})
        payload = (await call(http, f"/t/{TOKEN}/mcp", tool_call())).json()["result"]
        assert payload["isError"] is True and payload["content"][0]["text"].endswith("Проверьте запрос")


async def test_path_masked_in_logs(monkeypatch, caplog) -> None:
    async with running(monkeypatch) as http:
        caplog.set_level(logging.DEBUG)
        await call(http, f"/t/{TOKEN}/mcp", tool_call())
        await call(http, "/mcp", tool_call(), {"Authorization": f"Bearer {TOKEN}"})
        await call(http, "/mcp", tool_call())
        service_log = "".join(r.getMessage() for r in caplog.records if not r.name.startswith("httpx2"))
        assert TOKEN not in service_log and "/t/***/mcp" in service_log


async def test_inprocess_client_lists_tools() -> None:
    async with Client(main.mcp) as client:
        assert "whoami" in [t.name for t in (await client.list_tools()).tools]


def test_bearer_parser() -> None:
    assert bearer_token([(b"authorization", b"bearer abc")]) == "abc"
    assert bearer_token([(b"authorization", b"Token abc")]) is None
    assert bearer_token([]) is None


async def test_non_http_scope_passes_through() -> None:
    seen = []

    async def inner(scope, receive, send):
        seen.append(scope["type"])

    await TokenMiddleware(inner)({"type": "lifespan"}, None, None)  # type: ignore[arg-type]
    assert seen == ["lifespan"]


async def test_repository_errors(caplog) -> None:
    def server_error(request):
        return httpx2.Response(500, text=TOKEN)

    repo = BackendRepository(backend_client(server_error))
    with pytest.raises(ClientError, match="неожиданный"):
        await repo.me(TOKEN)

    with pytest.raises(ClientError, match=r"HTTP 500, GET /api/integrations/me") as status_error:
        await repo.me(TOKEN)
    assert TOKEN not in status_error.value.detail

    for response in (httpx2.Response(200, text="<html>" + TOKEN), httpx2.Response(200, json={"uuid": TOKEN})):
        wrong = BackendRepository(backend_client(lambda request, response=response: response))
        shape_text = r"неожиданного формата \(HTTP 200, GET /api/integrations/me, схема Whoami\)"
        with pytest.raises(ClientError, match=shape_text) as shape:
            await wrong.me(TOKEN)
        assert TOKEN not in shape.value.detail
        assert TOKEN not in caplog.text

    def broken(request):
        raise httpx2.ConnectError(TOKEN)

    with pytest.raises(ClientError, match="недоступен"):
        await BackendRepository(backend_client(broken)).me(TOKEN)
    assert TOKEN not in caplog.text
    for body in ({"x": 1}, {"detail": 5}):
        repo = BackendRepository(backend_client(lambda r, b=body: httpx2.Response(400, json=b)))
        with pytest.raises(ClientError, match="отклонил"):
            await repo.me(TOKEN)
    repo = BackendRepository(backend_client(lambda r: httpx2.Response(400, text="no json")))
    with pytest.raises(ClientError, match="отклонил"):
        await repo.me(TOKEN)
    with pytest.raises(UnauthorizedError):
        await BackendRepository(backend_client(lambda r: httpx2.Response(401))).me("x")


async def test_service_and_token_context() -> None:
    repo = BackendRepository(backend_client(ok_handler))
    service = WhoamiService(repo, RequestToken())
    with pytest.raises(UnauthorizedError):
        await service.whoami()
    reset = request_token.set(TOKEN)
    try:
        assert (await service.whoami()).email == "ivan@example.com"
    finally:
        request_token.reset(reset)


async def test_tool_errors_translation() -> None:
    @tool_errors
    async def failing() -> None:
        raise ClientError("Понятный текст")

    with pytest.raises(ToolError, match="Понятный текст"):
        await failing()


def test_settings_and_sentry(monkeypatch: pytest.MonkeyPatch) -> None:
    assert Settings().backend_url == "http://backend.test"
    utils.get_settings.cache_clear()
    utils.get_http_client.cache_clear()
    assert str(utils.get_http_client().base_url).startswith("http://backend.test")
    utils.get_http_client.cache_clear()
    with patch("sentry_sdk.init") as init:
        configure_sentry(SentrySettings(), "test")
        init.assert_not_called()
    monkeypatch.setenv("SENTRY_ENABLED", "true")
    with pytest.raises(ValueError, match="SENTRY_DSN"):
        configure_sentry(SentrySettings(), "test")
    monkeypatch.setenv("SENTRY_DSN", "https://public@example.invalid/1")
    with patch("sentry_sdk.init") as init:
        configure_sentry(SentrySettings(), "test")
        assert init.call_args.kwargs["before_send"] is scrub_event
    monkeypatch.setenv("SENTRY_TRACES_SAMPLE_RATE", "2")
    with pytest.raises(ValidationError):
        SentrySettings()


def test_sentry_scrub() -> None:
    event = {
        "request": {"headers": {"Authorization": f"Bearer {TOKEN}", "Accept": "x"}, "url": f"/t/{TOKEN}/mcp"},
        "extra": [TOKEN],
    }
    result = scrub_event(event, {})
    assert TOKEN not in repr(result) and result["request"]["headers"] == {"Accept": "x"}
