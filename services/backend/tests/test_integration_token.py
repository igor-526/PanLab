import asyncio
from collections.abc import AsyncGenerator
from hashlib import sha256

import pytest
from httpx2 import ASGITransport, AsyncClient
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncEngine

import main
from models import integration_tokens
from utils.configure_sentry import scrub_event
from utils.integration_tokens import IntegrationTokenCodec

REG = {
    "email": "ivan@example.com",
    "password": "test-password",
    "first_name": "Иван",
    "last_name": "Иванов",
    "middle_name": None,
}
URL = "https://panlab.example/api/auth/integration-token"
ME = "https://panlab.example/api/integrations/me"


@pytest.fixture
async def client(db: AsyncEngine) -> AsyncGenerator[AsyncClient]:
    async with AsyncClient(transport=ASGITransport(app=main.app)) as http:
        yield http


@pytest.fixture
async def other(db: AsyncEngine) -> AsyncGenerator[AsyncClient]:
    async with AsyncClient(transport=ASGITransport(app=main.app)) as http:
        yield http


def test_codec() -> None:
    codec = IntegrationTokenCodec()
    token = codec.generate()
    assert token.startswith("pl_") and len(token) == 3 + 43
    assert token != codec.generate()
    assert codec.digest(token) == sha256(token.encode()).hexdigest()


async def test_requires_session(client) -> None:
    for method in ("get", "post", "delete"):
        result = await client.request(method, URL)
        assert result.status_code == 401 and set(result.json()) == {"detail"}
    assert (await client.get(ME)).status_code == 401
    assert (await client.get(ME, headers={"X-Integration-Token": "pl_unknown"})).status_code == 401


async def test_lifecycle(client, other, db) -> None:
    assert (await client.post("https://panlab.example/api/auth/register", json=REG)).status_code == 200
    assert (await client.get(URL)).json() == {"exists": False, "created_at": None, "rotated_at": None}
    issued = (await client.post(URL)).json()
    token = issued["token"]
    assert token.startswith("pl_") and issued["rotated_at"] is None
    status = (await client.get(URL)).json()
    assert status["exists"] is True and "token" not in status and status["created_at"] == issued["created_at"]
    async with db.connect() as conn:
        row = (await conn.execute(select(integration_tokens))).one()
        assert row.token_hash == sha256(token.encode()).hexdigest() and token not in str(tuple(row))
    # Интеграционный маршрут принимает токен без cookie и не принимает cookie без токена.
    me = await other.get(ME, headers={"X-Integration-Token": token})
    assert me.status_code == 200 and me.json()["email"] == REG["email"]
    assert (await client.get(ME)).status_code == 401
    second = (await client.post(URL)).json()
    assert second["token"] != token and second["rotated_at"] is not None
    assert (await other.get(ME, headers={"X-Integration-Token": token})).status_code == 401
    assert (await other.get(ME, headers={"X-Integration-Token": second["token"]})).status_code == 200
    deleted = await client.delete(URL)
    assert deleted.status_code == 204 and not deleted.content
    assert (await client.get(URL)).json()["exists"] is False
    assert (await other.get(ME, headers={"X-Integration-Token": second["token"]})).status_code == 401


async def test_users_are_isolated(client, other, db) -> None:
    await client.post("https://panlab.example/api/auth/register", json=REG)
    await other.post("https://panlab.example/api/auth/register", json={**REG, "email": "petr@example.com"})
    first = (await client.post(URL)).json()["token"]
    assert (await other.get(URL)).json()["exists"] is False
    await other.post(URL)
    await other.delete(URL)
    assert (await client.get(URL)).json()["exists"] is True
    assert (await client.get(ME, headers={"X-Integration-Token": first})).json()["email"] == REG["email"]


async def test_concurrent_issue(client, db) -> None:
    await client.post("https://panlab.example/api/auth/register", json=REG)
    results = await asyncio.gather(*(client.post(URL) for _ in range(3)))
    assert {r.status_code for r in results} <= {200, 400}
    async with db.connect() as conn:
        assert len((await conn.execute(select(integration_tokens))).all()) == 1


async def test_inactive_user_rejected(client, db) -> None:
    await client.post("https://panlab.example/api/auth/register", json=REG)
    token = (await client.post(URL)).json()["token"]
    async with db.begin() as conn:
        await conn.execute(text("UPDATE users SET is_active = 0"))
    assert (await client.get(ME, headers={"X-Integration-Token": token})).status_code == 401


def test_openapi() -> None:
    schema = main.app.openapi()
    assert set(schema["paths"]["/api/auth/integration-token"]) == {"get", "post", "delete"}
    assert set(schema["paths"]["/api/integrations/me"]) == {"get"}
    assert schema["paths"]["/api/integrations/me"]["get"]["tags"] == ["Интеграции"]
    for path in ("/api/auth/integration-token", "/api/integrations/me"):
        for operation in schema["paths"][path].values():
            assert set(operation["responses"]) <= {"200", "204", "400", "401"}


def test_sentry_scrub() -> None:
    token = "pl_" + "a" * 43
    event = {
        "request": {"headers": {"X-Integration-Token": token, "Accept": "x"}, "url": f"https://h/t/{token}/mcp"},
        "message": [f"token {token}"],
    }
    result = scrub_event(event, {})
    assert token not in repr(result)
    assert result["request"]["headers"] == {"Accept": "x"}
