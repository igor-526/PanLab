from collections.abc import AsyncGenerator
from typing import Any
from uuid import uuid4

import pytest
from httpx2 import ASGITransport, AsyncClient, Response
from sqlalchemy.ext.asyncio import AsyncEngine

import main

WEB = "/api/cosmetics"
INTEGRATION = "/api/integrations/cosmetics"
NAME = "00000000-0000-0000-0000-000000000000"
STYLE = dict(hint="", align="left", bold=False, italic=False, underline=False)


@pytest.fixture
async def client(db: AsyncEngine) -> AsyncGenerator[AsyncClient]:
    async with AsyncClient(transport=ASGITransport(app=main.app), base_url="https://panlab.example") as http:
        response = await http.post(
            "/api/auth/register",
            json=dict(email="presets@example.com", password="test-password", first_name="Иван", last_name="Иванов"),
        )
        assert response.status_code == 200
        yield http


def error(response: Response, status: int = 400) -> str:
    assert response.status_code == status, response.text
    data = response.json()
    assert set(data) == {"detail"} and isinstance(data["detail"], str)
    return data["detail"]


def ok(response: Response) -> Any:
    assert response.status_code == 200, response.text
    return response.json()


async def new_column(client: AsyncClient, title: str, kind: str, **fields: Any) -> dict[str, Any]:
    body = dict(title=title, type=kind, header=STYLE, cell=STYLE, editable=True, fill=None, **fields)
    assert (await client.post(WEB + "/columns", json=body)).status_code == 204
    return ok(await client.get(WEB))["columns"][-1]


async def token(client: AsyncClient) -> dict[str, str]:
    return {"X-Integration-Token": ok(await client.post("/api/auth/integration-token"))["token"]}


def condition(column: str, operator: str, value: Any, logic: str | None = None) -> dict[str, Any]:
    return dict(column=column, operator=operator, value=value, logic=logic)


async def test_names_access_and_shared_lifecycle(client: AsyncClient) -> None:
    web_path, integration_path = WEB + "/presets", INTEGRATION + "/presets"
    error(await client.get(integration_path), 401)
    headers = await token(client)
    for name in ("", " \n", "а" * 64, "\x00"):
        error(await client.post(web_path, json={"name": name}))

    first = ok(await client.post(integration_path, headers=headers, json={"name": "  Ф  "}))["uuid"]
    item = f"{web_path}/{first}"
    assert ok(await client.get(web_path)) == [{"uuid": first, "name": "Ф"}]
    assert ok(await client.get(item)) == {
        "uuid": first,
        "name": "Ф",
        "filter": {"groups": []},
        "column_uuids": None,
        "sort": [],
        "totals": [],
    }
    error(await client.post(web_path, json={"name": "ф"}))
    second = ok(await client.post(web_path, json={"name": "И" * 63}))["uuid"]
    error(await client.post(item, json={"name": "и" * 63}))
    error(await client.post(item, json={"name": "Новое", "sort": []}))
    assert ok(await client.get(item))["name"] == "Ф"
    assert (await client.post(item, json={"name": " ф "})).status_code == 204
    assert any(row == {"uuid": first, "name": "ф"} for row in ok(await client.get(integration_path, headers=headers)))

    workspace = ok(await client.post("/api/workspaces", json={"name": "Второй"}))["uuid"]
    params = {"workspace_uuid": workspace}
    assert ok(await client.get(web_path, params=params)) == []
    other = ok(await client.post(web_path, params=params, json={"name": "ф"}))["uuid"]
    assert other != first
    for response in (
        await client.get(item, params=params),
        await client.post(item, params=params, json={"name": "Новое"}),
        await client.delete(item, params=params),
        await client.post(WEB + "/query", params=params, json={"preset_id": first}),
    ):
        assert error(response, 404) == "Пресет не найден"
    assert error(await client.post(WEB + "/query", json={"preset_id": str(uuid4())}), 404) == "Пресет не найден"
    error(await client.get(f"{web_path}/invalid"))
    error(await client.post(WEB + "/query", json={"preset_id": ""}))
    assert (await client.delete(f"{integration_path}/{first}", headers=headers)).status_code == 204
    error(await client.get(item), 404)
    error(await client.post(INTEGRATION + "/query", headers=headers, json={"preset_id": first}), 404)
    assert ok(await client.get(web_path)) == [{"uuid": second, "name": "И" * 63}]


async def test_resolver_projection_pagination_and_aggregates(client: AsyncClient) -> None:
    number = await new_column(client, "Объём", "integer")
    flag = await new_column(client, "Годен", "boolean")
    for name in ("А", "Б", "В"):
        assert (await client.post(WEB + "/rows", json={"name": name})).status_code == 204
    rows = ok(await client.get(WEB))["rows"]
    first = rows[0]["uuid"]
    assert (
        await client.post(f"{WEB}/rows/{first}/cells/{number['uuid']}", json={number["key"]: 0})
    ).status_code == 204
    assert (
        await client.post(f"{WEB}/rows/{first}/cells/{flag['uuid']}", json={flag["key"]: False})
    ).status_code == 204

    snapshot = dict(
        filter={"groups": [{"conditions": [condition(NAME, "contains", "")]}]},
        sort=[{"column": NAME, "direction": "desc"}],
        column_uuids=[flag["uuid"], number["uuid"]],
        totals=[
            {"column": number["uuid"], "function": "count_empty"},
            {"column": flag["uuid"], "function": "count_false"},
        ],
    )
    preset = ok(await client.post(WEB + "/presets", json=dict(snapshot, name="Вид")))["uuid"]
    headers = await token(client)
    base = {"preset_id": preset, "filter": 1, "sort": False, "search": "[", "totals": "?", "column_uuids": [2]}
    for offset in (0, 1):
        pagination = {"offset": offset, "limit": 1}
        direct = ok(await client.post(WEB + "/query", json=dict(snapshot, pagination=pagination)))
        web = ok(await client.post(WEB + "/query", json=dict(base, pagination=pagination)))
        integration = ok(
            await client.post(INTEGRATION + "/query", headers=headers, json=dict(base, pagination=pagination))
        )
        assert web["visible_column_uuids"] == [NAME, flag["uuid"], number["uuid"]]
        assert web["limit"] == 1 and web["offset"] == offset
        assert web["total"] == direct["total"] == integration["total"] == 3
        assert [row["uuid"] for row in web["rows"]] == [row["uuid"] for row in integration["rows"]]
        assert web["rows"] == direct["rows"]
        assert list(web["rows"][0]["values"]) == ["name", flag["key"], number["key"]]
        assert list(integration["rows"][0]["cells"]) == [flag["uuid"], number["uuid"]]
        assert web["totals"] == direct["totals"] == integration["totals"]
        assert [row["value"] for row in web["totals"]] == [2, 1]

    error(await client.post(WEB + "/query", json=dict(base, pagination={"limit": 0})))
    error(await client.post(WEB + "/query", json={"totals": snapshot["totals"]}))
    error(
        await client.post(
            WEB + "/presets",
            json={"name": "Неверная функция", "totals": [{"column": number["uuid"], "function": "count_false"}]},
        )
    )
    selections: tuple[dict[str, list[str]], ...] = ({}, {"column_uuids": []}, {"column_uuids": [NAME]})
    for index, selection in enumerate(selections):
        item = ok(await client.post(WEB + "/presets", json=dict(selection, name=f"Вид {index}")))["uuid"]
        result = ok(await client.post(WEB + "/query", json={"preset_id": item}))
        if index < 2:
            assert "visible_column_uuids" not in result and len(result["rows"][0]["values"]) == 3
        else:
            assert result["visible_column_uuids"] == [NAME]
    only_name = ok(await client.post(WEB + "/query", json={"column_uuids": []}))
    assert only_name["visible_column_uuids"] == [NAME]


async def test_references_cleanup_and_batch_rollback(client: AsyncClient) -> None:
    number = await new_column(client, "Объём", "integer")
    dictionary = await new_column(
        client, "Зона", "dictionary", multiple=True, options=[{"label": "А"}, {"label": "Б"}]
    )
    dictionary_id = dictionary["uuid"]
    kept, deleted = [item["uuid"] for item in dictionary["options"]]
    unknown = str(uuid4())
    web_path = WEB + "/presets"
    for payload in (
        {"column_uuids": [unknown]},
        {"column_uuids": [NAME, NAME]},
        {"filter": {"groups": [{"conditions": [condition(dictionary_id, "in", [unknown])]}]}},
        {"sort": [{"column": unknown, "direction": "asc"}]},
        {"totals": [{"column": unknown, "function": "count_empty"}]},
    ):
        error(await client.post(web_path, json=dict(payload, name="Не сохранить")))

    selector = [
        condition(NAME, "equals", "Крем"),
        condition(dictionary_id, "in", [deleted], "or"),
        condition(NAME, "equals", "Мыло", "and"),
        condition(dictionary_id, "not_in", [kept, deleted], "and"),
    ]
    groups = [
        {"conditions": [condition(dictionary_id, "in", [deleted])]},
        {"logic": "or", "conditions": selector},
        {"logic": "and", "conditions": [condition(number["uuid"], "gt", 5)]},
    ]
    snapshot: dict[str, Any] = {
        "filter": {"groups": groups},
        "column_uuids": [NAME, dictionary_id],
        "sort": [{"column": dictionary_id, "direction": "asc"}, {"column": NAME, "direction": "desc"}],
        "totals": [
            {"column": dictionary_id, "function": "count_empty"},
            {"column": number["uuid"], "function": "sum"},
        ],
    }
    ids = [ok(await client.post(web_path, json=dict(snapshot, name=name)))["uuid"] for name in ("Зона 1", "Зона 2")]
    headers = await token(client)
    options_path = f"{INTEGRATION}/columns/{dictionary_id}/options"
    ok(await client.post(options_path, headers=headers, json={"options": [{"uuid": kept, "label": "А1"}]}))
    for preset in ids:
        detail = ok(await client.get(f"{web_path}/{preset}"))
        current = detail["filter"]["groups"]
        assert [group["logic"] for group in current] == [None, "and"]
        assert current[0]["conditions"] == [
            selector[0],
            dict(selector[2], logic="or"),
            dict(selector[3], value=[kept]),
        ]
        assert detail["sort"] == snapshot["sort"] and detail["totals"] == snapshot["totals"]

    batch_path = INTEGRATION + "/batch/destructive"
    operations = [{"op": "delete_columns", "columns": [dictionary_id]}]
    ok(await client.post(batch_path, headers=headers, json={"operations": operations, "dry_run": True}))
    for preset in ids:
        detail = ok(await client.get(f"{web_path}/{preset}"))
        assert detail["column_uuids"] == snapshot["column_uuids"]
    assert ok(await client.get(WEB))["columns"][-1]["uuid"] == dictionary_id
    ok(await client.post(batch_path, headers=headers, json={"operations": operations}))
    for preset in ids:
        detail = ok(await client.get(f"{web_path}/{preset}"))
        assert detail["column_uuids"] == []
        assert detail["sort"] == snapshot["sort"][1:]
        assert detail["totals"] == snapshot["totals"][1:]
        assert detail["filter"]["groups"][0]["conditions"] == [selector[0], dict(selector[2], logic="or")]

    retained = ok(
        await client.post(web_path, json={"name": "Итог", "totals": [{"column": number["uuid"], "function": "sum"}]})
    )["uuid"]
    assert ok(await client.post(WEB + "/query", json={"preset_id": retained}))["totals"] == []
    assert ok(await client.get(f"{web_path}/{retained}"))["totals"]
