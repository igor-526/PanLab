from collections.abc import AsyncGenerator
from uuid import UUID, uuid4

import pytest
from httpx2 import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncEngine

import main

ROOT = "https://panlab.example/api/cosmetics"
INTEGRATION = "https://panlab.example/api/integrations/cosmetics"
NAME = "00000000-0000-0000-0000-000000000000"
STYLE = dict(hint="", align="left", bold=False, italic=False, underline=False)
BASE = dict(editable=True, header=STYLE, cell=STYLE, fill=None)
ACCOUNT = dict(email="read@example.com", password="test-password", first_name="Иван", last_name="Иванов")


async def register(http: AsyncClient, email: str) -> dict[str, str]:
    assert (
        await http.post("https://panlab.example/api/auth/register", json={**ACCOUNT, "email": email})
    ).status_code == 200
    token = (await http.post("https://panlab.example/api/auth/integration-token")).json()["token"]
    return {"X-Integration-Token": token}


@pytest.fixture
async def cookie(db: AsyncEngine) -> AsyncGenerator[AsyncClient]:
    async with AsyncClient(transport=ASGITransport(app=main.app)) as http:
        yield http


@pytest.fixture
async def other(db: AsyncEngine) -> AsyncGenerator[AsyncClient]:
    async with AsyncClient(transport=ASGITransport(app=main.app)) as http:
        yield http


@pytest.fixture
async def api(db: AsyncEngine) -> AsyncGenerator[AsyncClient]:
    async with AsyncClient(transport=ASGITransport(app=main.app)) as http:
        yield http


async def post(http: AsyncClient, path: str, data: dict) -> None:
    assert (await http.post(ROOT + path, json=data)).status_code == 204


@pytest.fixture
async def filled(cookie: AsyncClient, api: AsyncClient) -> dict[str, str]:
    headers = await register(cookie, ACCOUNT["email"])
    await post(cookie, "/columns", dict(BASE, title="Объём", type="integer"))
    await post(
        cookie,
        "/columns",
        dict(BASE, title="Зона", type="dictionary", multiple=True, options=[{"label": "А"}, {"label": "Б"}]),
    )
    await post(
        cookie, "/columns", dict(BASE, title="Тип", type="dictionary", multiple=False, options=[{"label": "Крем"}])
    )
    context = (await cookie.get(ROOT)).json()["formula_context"]
    formula = dict(
        BASE,
        title="Двойной",
        type="integer",
        editable=False,
        formula=dict(expression='col("Объём") * 2', context=context, revision=None),
    )
    await post(cookie, "/columns", formula)
    for name in ("Гель", "Крем"):
        await post(cookie, "/rows", {"name": name})
    state = (await cookie.get(ROOT)).json()
    volume, zone, kind, _ = [column["uuid"] for column in state["columns"][1:]]
    first, second = state["rows"]
    a, b = [option["uuid"] for option in state["columns"][2]["options"]]
    await post(cookie, f"/rows/{first['uuid']}/cells/{volume}", {"obem": 100})
    await post(cookie, f"/rows/{first['uuid']}/cells/{zone}", {"zona": [b, a]})
    await post(cookie, f"/rows/{first['uuid']}/cells/{kind}", {"tip": [state["columns"][3]["options"][0]["uuid"]]})
    return {
        **headers,
        "first": first["uuid"],
        "second": second["uuid"],
        "volume": volume,
        "zone": zone,
        "a": a,
        "b": b,
    }


async def test_requires_token(api: AsyncClient, filled: dict[str, str]) -> None:
    for method, path in (("get", "/schema"), ("post", "/query"), ("get", f"/rows/{uuid4()}")):
        for headers in ({}, {"X-Integration-Token": "pl_wrong"}):
            body: dict[str, str] | None = {} if method == "post" else None
            result = await api.request(method, INTEGRATION + path, headers=headers, json=body)
            assert result.status_code == 401 and isinstance(result.json()["detail"], str)


async def test_schema_matches_table(api: AsyncClient, cookie: AsyncClient, filled: dict[str, str]) -> None:
    headers = {"X-Integration-Token": filled["X-Integration-Token"]}
    schema = (await api.get(INTEGRATION + "/schema", headers=headers)).json()["columns"]
    table = (await cookie.get(ROOT)).json()["columns"]
    assert [c["uuid"] for c in schema] == [c["uuid"] for c in table]
    assert schema[0]["uuid"] == NAME and schema[0]["title"] == "Наименование"
    zone = schema[2]
    assert zone["multiple"] is True and [o["label"] for o in zone["options"]] == ["А", "Б"] and zone["formula"] is None
    assert schema[4]["formula"]["revision"] == 1 and schema[4]["editable"] is False
    assert set(zone) == {"uuid", "title", "type", "editable", "pinned", "multiple", "options", "formula"}


async def test_query_projection_and_parity(api: AsyncClient, cookie: AsyncClient, filled: dict[str, str]) -> None:
    headers = {"X-Integration-Token": filled["X-Integration-Token"]}
    query = {
        "filter": {"groups": [{"conditions": [{"column": filled["volume"], "operator": "gt", "value": 50}]}]},
        "sort": [{"column": NAME, "direction": "asc"}],
    }
    result = (await api.post(INTEGRATION + "/query", json=query, headers=headers)).json()
    expected = (await cookie.post(ROOT + "/query", json=query)).json()
    assert result["total"] == expected["total"] == 1
    assert [r["uuid"] for r in result["rows"]] == [r["uuid"] for r in expected["rows"]]
    row = result["rows"][0]
    assert set(row) == {"uuid", "name", "cells"} and row["name"] == "Гель"
    zone, kind = (c["uuid"] for c in expected["columns"][2:4])
    assert [o["label"] for o in row["cells"][zone]] == ["А", "Б"]
    assert row["cells"][kind]["label"] == "Крем"
    assert row["cells"][filled["volume"]] == 100 and NAME not in row["cells"]
    assert row["cells"][expected["columns"][4]["uuid"]] == 200
    everything = (await api.post(INTEGRATION + "/query", json={}, headers=headers)).json()
    assert everything["total"] == 2
    empty = next(r for r in everything["rows"] if r["name"] == "Крем")
    assert all(
        value is None for value in empty["cells"].values() if value != empty["cells"][expected["columns"][4]["uuid"]]
    )


async def test_single_row_and_errors(api: AsyncClient, other: AsyncClient, filled: dict[str, str]) -> None:
    headers = {"X-Integration-Token": filled["X-Integration-Token"]}
    row = (await api.get(f"{INTEGRATION}/rows/{filled['first']}", headers=headers)).json()
    assert row["uuid"] == filled["first"] and row["name"] == "Гель"
    stranger = await register(other, "petr@example.com")
    for path in (filled["first"], str(uuid4())):
        result = await api.get(f"{INTEGRATION}/rows/{path}", headers=stranger)
        assert result.status_code == 400 and isinstance(result.json()["detail"], str)
    own = (await other.post(INTEGRATION + "/query", json={}, headers=stranger)).json()
    assert own == {"total": 0, "rows": [], "totals": []}
    foreign = {"filter": {"groups": [{"conditions": [{"column": str(uuid4()), "operator": "equals", "value": "x"}]}]}}
    bad_limit = {"pagination": {"limit": 101}}
    wrong_operator = {
        "filter": {"groups": [{"conditions": [{"column": filled["volume"], "operator": "regex", "value": "x"}]}]}
    }
    for body in (foreign, bad_limit, wrong_operator):
        result = await api.post(INTEGRATION + "/query", json=body, headers=headers)
        assert result.status_code == 400 and isinstance(result.json()["detail"], str)
    assert UUID(filled["a"])


def test_openapi() -> None:
    schema = main.app.openapi()

    def properties(path):
        request = schema["paths"][path]["post"]["requestBody"]["content"]["application/json"]["schema"]
        return schema["components"]["schemas"][request["$ref"].split("/")[-1]]["properties"]

    web = properties("/api/cosmetics/query")
    integration = properties("/api/integrations/cosmetics/query")
    assert set(web) - set(integration) == {"search"}
    assert web["search"]["type"] == "string" and web["search"]["default"] == ""
    assert integration["totals"]["description"] == (
        "Итоги колонок по всем строкам фильтра, допустимы только при активном фильтре"
    )
    assert "при активном фильтре или поиске" in web["totals"]["description"]
    assert {key: web[key] for key in integration} == {
        **integration,
        "totals": {**integration["totals"], "description": web["totals"]["description"]},
    }
    for path in ("/schema", "/query", "/rows/{row}"):
        for method, operation in schema["paths"]["/api/integrations/cosmetics" + path].items():
            if method != "delete" and not (path == "/rows/{row}" and method == "post"):
                assert set(operation["responses"]) <= {"200", "400", "401"}
            assert operation["tags"] == ["Интеграции"]


async def test_validate_reports_aggregates(api: AsyncClient, cookie: AsyncClient, filled: dict[str, str]) -> None:
    headers = {"X-Integration-Token": filled["X-Integration-Token"]}
    body = {"expression": 'sum(col("Объём"))', "type": "integer"}
    result = (await api.post(INTEGRATION + "/formulas/validate", json=body, headers=headers)).json()
    assert result["valid"] is True
    assert [(a["expression"], a["issue"]) for a in result["aggregates"]] == [('sum(col("Объём"))', None)]
    bad = dict(body, expression='sum(col("Наименование"))')
    result = (await api.post(INTEGRATION + "/formulas/validate", json=bad, headers=headers)).json()
    assert result["valid"] is False and "Допустимо" in result["errors"][0]
    query = {"filter": {"groups": []}, "totals": [{"column": filled["volume"], "function": "sum"}]}
    response = await api.post(INTEGRATION + "/query", json=query, headers=headers)
    assert response.status_code == 400 and "активном фильтре" in response.json()["detail"]
