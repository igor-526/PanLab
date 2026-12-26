from collections.abc import AsyncGenerator
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from httpx2 import ASGITransport, AsyncClient
from sqlalchemy import event, func, select
from sqlalchemy.ext.asyncio import AsyncEngine

import main
from models import cosmetic_columns, cosmetics
from repositories.workspace_repository import WorkspaceRepository

ACCOUNT = {"email": "spaces@example.com", "password": "test-password", "first_name": "Иван", "last_name": "Иванов"}
WEB = "/api/workspaces"
MCP = "/api/integrations/workspaces"
TOOLS = "/api/integrations/cosmetics"


@pytest.fixture
async def client(db: AsyncEngine) -> AsyncGenerator[AsyncClient]:
    @event.listens_for(db.sync_engine, "checkout")
    def enforce_foreign_keys(connection, *args) -> None:
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    async with AsyncClient(transport=ASGITransport(app=main.app), base_url="https://panlab.example") as http:
        yield http


async def register(client: AsyncClient, email: str = ACCOUNT["email"]) -> str:
    response = await client.post("/api/auth/register", json={**ACCOUNT, "email": email})
    assert response.status_code == 200
    return response.json()["workspace_uuid"]


async def token_headers(client: AsyncClient) -> dict[str, str]:
    response = await client.post("/api/auth/integration-token")
    assert response.status_code == 200
    return {"X-Integration-Token": response.json()["token"]}


@pytest.mark.parametrize("integration", [False, True])
async def test_workspace_lifecycle(
    client: AsyncClient, db: AsyncEngine, monkeypatch: pytest.MonkeyPatch, integration: bool
) -> None:
    path = MCP if integration else WEB
    assert (await client.get(path)).status_code == 401
    foreign = await register(client, "foreign@example.com")
    first = await register(client)
    token = await token_headers(client)
    headers = token if integration else {}
    initial = {"uuid": first, "name": "Личное", "is_primary": True}
    assert (await client.get(path, headers=headers)).json() == {"workspaces": [initial]}
    assert (await client.delete(f"{path}/{first}", headers=headers)).status_code == 400
    for name in (" ", "a" * 101, "a\0b"):
        assert (await client.post(path, headers=headers, json={"name": name})).status_code == 400
    created = await client.post(path, headers=headers, json={"name": "  Личное  "})
    assert created.status_code == 200
    second = created.json()["uuid"]
    assert created.json() == {"uuid": second, "name": "Личное", "is_primary": False}
    renamed = await client.post(f"{path}/{second}", headers=headers, json={"name": "Другой"})
    assert renamed.json() == {"uuid": second, "name": "Другой", "is_primary": False}
    for missing in (foreign, str(uuid4())):
        assert (await client.post(f"{path}/{missing}", headers=headers, json={"name": "Чужой"})).json() == {
            "detail": "Воркспейс недоступен"
        }
        assert (await client.post(f"{path}/{missing}/primary", headers=headers)).status_code == 400
        assert (await client.delete(f"{path}/{missing}", headers=headers)).status_code == 400

    folder = (await client.post("/api/knowledge/folders", json={"name": "Папка", "parent_uuid": None})).json()["uuid"]
    article = (await client.post("/api/knowledge/articles", json={"name": "Статья", "parent_uuid": folder})).json()[
        "uuid"
    ]
    assert (await client.post(f"/api/knowledge/articles/{article}", json={"markdown": "# Текст"})).status_code == 204
    assert (await client.post(f"{TOOLS}/rows", headers=token, json={"name": "Первый"})).status_code == 200
    assert (
        await client.post(f"{TOOLS}/columns", headers=token, json={"title": "Объём", "type": "integer"})
    ).status_code == 200

    assert (await client.post(f"{path}/{second}/primary", headers=headers)).status_code == 204
    assert (await client.post(f"{path}/{second}/primary", headers=headers)).status_code == 204
    assert (await client.post("/api/auth/refresh")).status_code == 204
    assert (await client.get("/api/auth/me")).json()["workspace_uuid"] == second
    login = await client.post("/api/auth/login", json={key: ACCOUNT[key] for key in ("email", "password")})
    assert login.json()["workspace_uuid"] == second
    assert (await client.get("/api/integrations/me", headers=token)).json()["workspace_uuid"] == second
    assert (await client.get("/api/cosmetics")).json()["total"] == 0
    assert (await client.get("/api/cosmetics", params={"workspace_uuid": first})).json()["total"] == 1
    assert (await client.post(f"{path}/{first}/primary", headers=headers)).status_code == 204

    for params in ({}, *({"replacement_uuid": value} for value in (first, foreign, str(uuid4())))):
        assert (await client.delete(f"{path}/{first}", headers=headers, params=params)).status_code == 400
    before = (await client.get(path, headers=headers)).json()
    with monkeypatch.context() as patch:
        patch.setattr(WorkspaceRepository, "delete", AsyncMock(side_effect=RuntimeError("test rollback")))
        failed = await client.delete(f"{path}/{first}", headers=headers, params={"replacement_uuid": second})
        assert failed.status_code == 400
    assert (await client.get(path, headers=headers)).json() == before

    assert (
        await client.delete(f"{path}/{first}", headers=headers, params={"replacement_uuid": second})
    ).status_code == 204
    assert (await client.get(path, headers=headers)).json() == {
        "workspaces": [{"uuid": second, "name": "Другой", "is_primary": True}]
    }
    assert (await client.get("/api/integrations/me", headers=token)).json()["workspace_uuid"] == second
    assert (await client.get(f"/api/knowledge/articles/{article}")).json()["markdown"] == "# Текст"
    async with db.connect() as conn:
        for table in (cosmetics, cosmetic_columns):
            assert await conn.scalar(select(func.count()).select_from(table)) == 0


async def test_table_selection_and_target_isolation(client: AsyncClient) -> None:
    foreign = await register(client, "foreign@example.com")
    first = await register(client)
    token = await token_headers(client)
    second = (await client.post(WEB, json={"name": "Другой"})).json()["uuid"]
    assert (await client.post("/api/cosmetics/rows", json={"name": "Без цели"})).status_code == 400
    row = (await client.post(f"{TOOLS}/rows", headers=token, json={"name": "Первый"})).json()["uuid"]
    column = (
        await client.post(
            f"{TOOLS}/columns/formula", headers=token, json={"title": "Счёт", "type": "integer", "expression": "1"}
        )
    ).json()["uuid"]
    target = {"workspace_uuid": second}
    result = await client.post("/api/cosmetics/rows", params=target, json={"name": "Второй"})
    assert result.status_code == 204
    for workspace in (foreign, str(uuid4())):
        denied = await client.get("/api/cosmetics", params={"workspace_uuid": workspace})
        assert denied.status_code == 400 and denied.json() == {"detail": "Воркспейс недоступен"}

    for path, body in (
        (f"/rows/{row}", {"name": "Изменено"}),
        ("/formulas/validate", {"expression": "2", "type": "integer", "column": column}),
        ("/batch/destructive", {"operations": [{"op": "delete_rows", "rows": [row]}]}),
    ):
        denied = await client.post(TOOLS + path, headers=token, params=target, json=body)
        assert denied.status_code == 400 and set(denied.json()) == {"detail"}
    assert (await client.get(f"{TOOLS}/rows/{row}", headers=token)).json()["name"] == "Первый"
    assert (await client.get("/api/cosmetics", params={"workspace_uuid": first})).json()["total"] == 1
    assert (await client.get("/api/cosmetics", params=target)).json()["total"] == 1
