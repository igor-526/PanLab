import asyncio
from collections.abc import AsyncGenerator
from pathlib import Path
from unittest.mock import AsyncMock
from uuid import UUID

import jwt
import pytest
from httpx2 import ASGITransport, AsyncClient
from pydantic import ValidationError
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

import main
from models import metadata, users, workspaces
from repositories.workspace_repository import WorkspaceRepository
from settings import Settings
from utils import database
from utils.passwords import Passwords

BASE = "https://panlab.example/api/auth/"
LOGIN = {"email": "ivan@example.com", "password": "test-password"}
REG = {**LOGIN, "first_name": "Иван", "last_name": "Иванов", "middle_name": "Иванович"}
PROFILE = {"uuid", "email", "first_name", "last_name", "middle_name", "workspace_uuid", "created_at"}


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


@pytest.fixture
async def client(db: AsyncEngine) -> AsyncGenerator[AsyncClient]:
    async with AsyncClient(transport=ASGITransport(app=main.app), base_url=BASE) as http:
        yield http


async def test_register_and_cookies(client, db, monkeypatch):
    assert (await client.get("settings")).json() == {"registration_enabled": True}
    assert (await client.get("me")).status_code == 401
    result = await client.post("register", json={**REG, "email": " Ivan@Example.COM "})
    assert result.status_code == 200, result.text
    profile = result.json()
    assert set(profile) == PROFILE
    assert profile["email"] == LOGIN["email"]
    assert profile["created_at"].endswith("Z")
    assert (await client.get("me")).json() == profile
    for name, lifetime in (("access_token", 900), ("refresh_token", 604800)):
        cookie = next(c for c in result.headers.get_list("set-cookie") if c.startswith(name + "="))
        for attr in ("HttpOnly", "SameSite=lax", "Path=/", "Secure", f"Max-Age={lifetime}"):
            assert attr in cookie
    async with db.connect() as conn:
        row = (await conn.execute(select(users))).one()
        assert row.password_hash.startswith("pbkdf2_sha256$") and REG["password"] not in row.password_hash
        assert row.uuid == UUID(profile["uuid"])
        assert (await conn.scalar(select(workspaces.c.user_id))) == row.id
    assert (await client.post("register", json=REG)).status_code == 400
    logout = await client.post("logout")
    assert logout.status_code == 204 and not logout.content
    assert not client.cookies
    assert all("Max-Age=0" in c and "Path=/" in c for c in logout.headers.get_list("set-cookie"))
    assert (await client.post("logout")).status_code == 204
    assert (await client.post("refresh")).status_code == 401
    monkeypatch.setattr(main.settings, "registration_enabled", False)
    assert (await client.get("settings")).json() == {"registration_enabled": False}
    disabled = await client.post("register", json={**REG, "email": "user@example.com"})
    assert disabled.status_code == 400 and disabled.json() == {"detail": "Регистрация новых пользователей отключена"}
    assert not disabled.cookies
    monkeypatch.setattr(main.settings, "debug", True)
    logged = await client.post("login", json={**LOGIN, "email": " IVAN@example.com "})
    assert logged.json() == profile and "Secure" not in logged.headers["set-cookie"]
    assert (await client.post("refresh")).status_code == 204
    async with db.connect() as conn:
        assert await conn.scalar(select(func.count()).select_from(users)) == 1


async def test_registration_race(client, db):
    results = await asyncio.gather(client.post("register", json=REG), client.post("register", json=REG))
    assert sorted(r.status_code for r in results) == [200, 400]
    assert "уже существует" in next(r for r in results if r.status_code == 400).json()["detail"]
    async with db.connect() as conn:
        for table in (users, workspaces):
            assert await conn.scalar(select(func.count()).select_from(table)) == 1


async def test_workspace_failure_rolls_back(client, db, monkeypatch, caplog):
    monkeypatch.setattr(WorkspaceRepository, "create", AsyncMock(side_effect=RuntimeError(REG["password"])))
    result = await client.post("register", json=REG)
    assert result.status_code == 400 and not result.cookies
    assert REG["password"] not in result.text + caplog.text
    async with db.connect() as conn:
        assert await conn.scalar(select(users.c.id)) is None


async def test_edit_and_isolation(client):
    a = (await client.post("register", json=REG)).json()
    b = (await client.post("register", json={**REG, "email": "other@example.com"})).json()
    assert a["uuid"] != b["uuid"] and a["workspace_uuid"] != b["workspace_uuid"]
    for data in (
        {},
        {"first_name": " "},
        {"last_name": None},
        {"email": None},
        {"email": "invalid"},
        {"email": "new@example.com"},
        {"current_password": LOGIN["password"]},
        {"uuid": a["uuid"]},
        {"workspace_uuid": a["workspace_uuid"]},
        {"password": "new-password"},
        {"is_active": False},
        {"email": LOGIN["email"], "current_password": LOGIN["password"]},
    ):
        result = await client.post("me", json=data)
        assert result.status_code == 400 and set(result.json()) == {"detail"}
    assert (await client.get("me")).json() == b
    assert (await client.post("me", json={"email": "new@example.com", "current_password": "oops"})).status_code == 401
    data = {"email": "NEW@example.com", "first_name": "Пётр", "last_name": "Петров", "middle_name": None}
    profile = {**b, **data, "email": "new@example.com"}
    saved = await client.post("me", json={**data, "current_password": LOGIN["password"]})
    assert saved.json() == profile
    assert (await client.post("me", json={"email": "NEW@example.com"})).json() == profile
    assert (await client.post("me", json={"middle_name": "Петрович"})).json() == {**profile, "middle_name": "Петрович"}
    assert (await client.post("me", json={"middle_name": None})).json() == profile
    assert (await client.get("me")).json() == profile
    assert (await client.post("login", json={**LOGIN, "email": b["email"]})).status_code == 401
    assert (await client.post("login", json={**LOGIN, "email": profile["email"]})).json() == profile
    assert (await client.post("login", json=LOGIN)).json() == a


async def test_password_revokes_prior_tokens(client):
    profile = (await client.post("register", json=REG)).json()
    prior = dict(client.cookies)
    data = {"current_password": LOGIN["password"], "new_password": "a-different-password"}
    assert (await client.post("change-password", json={**data, "current_password": "oops"})).status_code == 401
    assert (await client.post("change-password", json={**data, "new_password": LOGIN["password"]})).status_code == 400
    result = await client.post("change-password", json=data)
    assert result.status_code == 204 and not result.content
    assert (await client.get("me")).json() == profile
    assert all(client.cookies[key] != value for key, value in prior.items())
    client.cookies.clear()
    client.cookies.update(prior)
    assert (await client.get("me")).status_code == 401
    assert (await client.post("refresh")).status_code == 401
    assert (await client.post("login", json=LOGIN)).status_code == 401
    assert (await client.post("login", json={**LOGIN, "password": data["new_password"]})).json() == profile


async def test_jwt_checks(client, db):
    await client.post("register", json=REG)
    key = main.settings.jwt_secret_key.get_secret_value()
    prior = dict(client.cookies)
    for name, other in (("access_token", "refresh_token"), ("refresh_token", "access_token")):
        claims = jwt.decode(prior[name], key, algorithms=["HS256"])
        for token in (
            prior[other],
            prior[name] + "bad",
            jwt.encode({**claims, "exp": 1}, key, algorithm="HS256"),
            jwt.encode({**claims, "sub": "no-uuid"}, key, algorithm="HS256"),
        ):
            client.cookies.clear()
            client.cookies.set(name, token)
            response = await client.get("me") if name == "access_token" else await client.post("refresh")
            assert response.status_code == 401
    client.cookies.clear()
    client.cookies.set("refresh_token", prior["refresh_token"], domain="panlab.example")
    refreshed = await client.post("refresh")
    assert refreshed.status_code == 204 and not refreshed.content
    assert all(refreshed.cookies[key] != value for key, value in prior.items())
    assert (await client.get("me")).status_code == 200
    async with db.begin() as conn:
        await conn.execute(update(users).values(is_active=False))
    assert (await client.get("me")).status_code == 401
    assert (await client.post("refresh")).status_code == 401
    assert (await client.post("login", json=LOGIN)).status_code == 401


@pytest.mark.parametrize("origin", ["*", "null", "https://site.example/path", "https://*.example"])
def test_invalid_settings(origin, monkeypatch):
    with pytest.raises(ValidationError):
        Settings(cors_origins=[origin])
    monkeypatch.delenv("JWT_SECRET_KEY")
    with pytest.raises(ValidationError):
        Settings()


async def test_credentials_before_database(monkeypatch):
    monkeypatch.setattr(database, "SessionFactory", lambda: pytest.fail("Нет JWT, БД не нужна"))
    async with AsyncClient(transport=ASGITransport(app=main.app), base_url=BASE) as http:
        assert (await http.get("me")).status_code == 401
        assert (await http.post("refresh")).status_code == 401
        assert (await http.post("me", json={"first_name": "Иван"})).status_code == 401
        assert (await http.post("change-password", json={})).status_code == 401


async def test_short_password(client):
    assert (await client.post("register", json={**REG, "password": "a"})).status_code == 400
    assert (await client.post("register", json=REG)).status_code == 200
    assert (await client.post("login", json={**LOGIN, "password": "a"})).status_code == 401


async def test_commit_failure_does_not_issue_cookies(client, db):
    from sqlalchemy import event

    @event.listens_for(db.sync_engine, "commit", once=True)
    def fail_commit(connection):
        raise RuntimeError("commit failed")

    result = await client.post("register", json=REG)
    assert result.status_code == 400 and not result.cookies
    async with db.connect() as conn:
        assert await conn.scalar(select(users.c.id)) is None
