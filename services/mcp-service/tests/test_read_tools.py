import json
from uuid import UUID

import httpx2
import pytest
from mcp import Client

import main
from api.tables import NULL_UUID, SEARCH_DESCRIPTION
from core.entities import FilterOperator, SortDirection
from core.exceptions import ClientError
from core.schemas import FilterSpec, SortRule
from core.services import CosmeticReadService
from repositories.cosmetic_repository import CosmeticRepository
from utils.request_token import RequestToken
from utils.token_context import request_token

from .test_service import PROFILE, TOKEN, backend_client, call, rpc, running

ROW: dict = {
    "uuid": "6f1c1c1e-0000-4000-8000-000000000010",
    "name": "Гель",
    "cells": {NULL_UUID.replace("0", "1", 1): None},
}
OPTION = {"uuid": "6f1c1c1e-0000-4000-8000-000000000020", "label": "А"}
SCHEMA = {
    "columns": [
        {
            "uuid": NULL_UUID,
            "title": "Наименование",
            "type": "text",
            "editable": True,
            "pinned": True,
            "multiple": None,
            "options": None,
            "formula": None,
        },
        {
            "uuid": "6f1c1c1e-0000-4000-8000-000000000003",
            "title": "Зона",
            "type": "dictionary",
            "editable": True,
            "pinned": False,
            "multiple": False,
            "options": [OPTION],
            "formula": None,
        },
    ]
}
PATH = f"/t/{TOKEN}/mcp"
COLUMN_SELECTION_TOOLS = {"list_cosmetics", "search_cosmetics", "get_cosmetic", "get_cosmetics"}


def backend(request: httpx2.Request) -> httpx2.Response:
    assert request.headers["X-Integration-Token"] == TOKEN
    path = request.url.path
    if path.endswith("/schema"):
        return httpx2.Response(200, json=SCHEMA)
    if path.endswith("/query"):
        body = json.loads(request.content)
        limit = body["pagination"]["limit"]
        if not 1 <= limit <= 100 or body["pagination"]["offset"] < 0:
            return httpx2.Response(400, json={"detail": "Неверные границы страницы"})
        return httpx2.Response(200, json={"total": 3, "rows": [ROW] * min(limit, 3 - body["pagination"]["offset"])})
    if path.endswith(ROW["uuid"]):
        return httpx2.Response(200, json=ROW)
    return httpx2.Response(400, json={"detail": "Средство не найдено"})


async def tool(http, name: str, arguments: dict) -> dict:
    response = await call(http, PATH, rpc("tools/call", {"name": name, "arguments": arguments}))
    return response.json()["result"]


async def test_tools_listed_read_only(monkeypatch) -> None:
    async with running(monkeypatch) as http:
        http.state["handler"] = backend
        listed = (await call(http, PATH, rpc("tools/list"))).json()["result"]["tools"]
        by_name = {t["name"]: t for t in listed}
        reading = {"whoami", "get_table_schema"} | COLUMN_SELECTION_TOOLS
        assert reading <= set(by_name)
        for name in reading:
            item = by_name[name]
            assert item["annotations"]["readOnlyHint"] is True and item["description"].isascii()
        filter_schema = by_name["search_cosmetics"]["inputSchema"]["properties"]
        arguments = {"filter", "sort", "limit", "offset", "totals", "workspace_uuid", "column_uuids", "preset_id"}
        assert arguments == set(filter_schema)
        for name in COLUMN_SELECTION_TOOLS:
            item = by_name[name]
            assert "column_uuids" in item["description"]
            assert "column_uuids" in item["inputSchema"]["properties"]
            assert "column_uuids" not in item["inputSchema"].get("required", [])
        assert "column_uuids" not in by_name["get_table_schema"]["inputSchema"]["properties"]
        assert "FilterGroup" in json.dumps(by_name["search_cosmetics"]["inputSchema"])
        assert "FilterOperator" in json.dumps(by_name["search_cosmetics"]["inputSchema"])
        assert (
            "first" in by_name["get_table_schema"]["description"].lower()
            and "UUID" in by_name["get_table_schema"]["description"]
        )
        for operator in FilterOperator:
            assert operator.value in SEARCH_DESCRIPTION


async def test_schema_and_resource(monkeypatch) -> None:
    async with running(monkeypatch) as http:
        http.state["handler"] = backend
        result = await tool(http, "get_table_schema", {})
        assert json.loads(result["content"][0]["text"]) == SCHEMA
        resource = await call(http, PATH, rpc("resources/read", {"uri": "panlab://schema"}))
        assert json.loads(resource.json()["result"]["contents"][0]["text"]) == SCHEMA


@pytest.mark.parametrize(
    ("name", "method", "route", "arguments"),
    [
        ("list_cosmetics", "POST", "/query", {}),
        ("search_cosmetics", "POST", "/query", {}),
        ("get_cosmetic", "GET", f"/rows/{ROW['uuid']}", {"row": ROW["uuid"]}),
        ("get_cosmetics", "POST", "/rows/get", {"rows": [ROW["uuid"]]}),
    ],
)
@pytest.mark.parametrize("selection", ["all", "empty", "two"])
async def test_reads_forward_column_selection(monkeypatch, name, method, route, arguments, selection) -> None:
    workspace_uuid = str(UUID(int=100))
    schema = {
        "columns": [
            *SCHEMA["columns"],
            {**SCHEMA["columns"][0], "uuid": str(UUID(int=1)), "title": "Цена"},
            {**SCHEMA["columns"][0], "uuid": str(UUID(int=2)), "title": "Объём"},
        ]
    }
    all_cells = dict(zip((column["uuid"] for column in schema["columns"][1:]), [None, "10", "50"], strict=True))
    calls = []

    def spy(request):
        calls.append(request)
        if request.url.path.endswith("/schema"):
            return httpx2.Response(200, json=schema)
        row = {**ROW, "cells": expected_cells}
        if route == "/query":
            return httpx2.Response(200, json={"total": 1, "rows": [row]})
        return httpx2.Response(200, json=row if method == "GET" else {"rows": [row]})

    async with running(monkeypatch) as http:
        http.state["handler"] = spy
        workspace = {"workspace_uuid": workspace_uuid}
        listed = await tool(http, "get_table_schema", workspace)
        catalog = json.loads(listed["content"][0]["text"])
        assert catalog == schema
        selected = {"all": None, "empty": [], "two": [c["uuid"] for c in catalog["columns"][-2:]]}[selection]
        expected_cells = {key: value for key, value in all_cells.items() if selected is None or key in selected}
        columns = {} if selected is None else {"column_uuids": selected}

        response = await tool(http, name, {**arguments, **workspace, **columns})
        assert not response.get("isError"), response
        result = json.loads(response["content"][0]["text"])
        assert (result if method == "GET" else result["rows"][0]) == {**ROW, "cells": expected_cells}

    schema_request, read_request = calls
    assert schema_request.url.params.multi_items() == [("workspace_uuid", workspace_uuid)]
    assert read_request.method == method
    assert read_request.url.path == f"/api/integrations/cosmetics{route}"
    assert read_request.url.params.get("workspace_uuid") == workspace_uuid
    if method == "GET":
        assert read_request.url.params.get_list("column_uuids") == ([] if selected is None else selected or [""])
    else:
        body = json.loads(read_request.content)
        if selected is None:
            assert "column_uuids" not in body
        else:
            assert body["column_uuids"] == selected


async def test_pages_and_next_offset(monkeypatch) -> None:
    async with running(monkeypatch) as http:
        http.state["handler"] = backend
        first = json.loads((await tool(http, "list_cosmetics", {"limit": 2}))["content"][0]["text"])
        assert first["total"] == 3 and len(first["rows"]) == 2 and first["next_offset"] == 2
        last = json.loads((await tool(http, "search_cosmetics", {"limit": 2, "offset": 2}))["content"][0]["text"])
        assert last["next_offset"] is None
        for arguments in ({"limit": 0}, {"limit": 101}, {"offset": -1}):
            failed = await tool(http, "list_cosmetics", arguments)
            assert failed["isError"] is True and failed["content"][0]["text"].endswith("Неверные границы страницы")


async def test_search_sends_filter_and_sort(monkeypatch) -> None:
    async with running(monkeypatch) as http:
        seen = []

        def spy(request):
            if request.url.path.endswith("/query"):
                seen.append(json.loads(request.content))
            return backend(request)

        http.state["handler"] = spy
        arguments = {
            "filter": {"groups": [{"conditions": [{"column": NULL_UUID, "operator": "contains", "value": "a"}]}]},
            "sort": [{"column": NULL_UUID, "direction": "desc"}],
        }
        result = await tool(http, "search_cosmetics", arguments)
        assert not result.get("isError")
        assert seen[0]["filter"]["groups"][0]["conditions"][0]["operator"] == "contains"
        assert seen[0]["sort"] == [{"column": NULL_UUID, "direction": "desc"}]
        invalid = await tool(http, "search_cosmetics", {"filter": {"groups": [{"conditions": [{"column": "x"}]}]}})
        assert invalid["isError"] is True


async def test_single_row(monkeypatch) -> None:
    async with running(monkeypatch) as http:
        http.state["handler"] = backend
        found = await tool(http, "get_cosmetic", {"row": ROW["uuid"]})
        assert json.loads(found["content"][0]["text"])["name"] == "Гель"
        missing = await tool(http, "get_cosmetic", {"row": "6f1c1c1e-0000-4000-8000-0000000000ff"})
        assert missing["isError"] is True and "не найдено" in missing["content"][0]["text"]


async def test_unauthorized_and_errors(monkeypatch) -> None:
    async with running(monkeypatch) as http:
        http.state["handler"] = lambda request: httpx2.Response(401, json={"detail": "x"})
        denied = await tool(http, "get_table_schema", {})
        assert denied["isError"] is True and "недействителен" in denied["content"][0]["text"]
        anonymous = await call(http, "/mcp", rpc("tools/call", {"name": "get_table_schema", "arguments": {}}))
        assert anonymous.status_code == 401


async def test_search_sends_totals(monkeypatch) -> None:
    async with running(monkeypatch) as http:
        seen = []

        def spy(request):
            if request.url.path.endswith("/query"):
                seen.append(json.loads(request.content))
                return httpx2.Response(
                    200,
                    json={
                        "total": 3,
                        "rows": [],
                        "totals": [{"column": NULL_UUID, "function": "count", "value": 3, "issue": None}],
                    },
                )
            return backend(request)

        http.state["handler"] = spy
        arguments = {"totals": [{"column": NULL_UUID, "function": "count"}], "limit": 1}
        page = json.loads((await tool(http, "search_cosmetics", arguments))["content"][0]["text"])
        assert seen[0]["totals"] == [{"column": NULL_UUID, "function": "count"}]
        assert page["totals"] == [{"column": NULL_UUID, "function": "count", "value": 3, "issue": None}]
        bad = await tool(http, "search_cosmetics", {"totals": [{"column": NULL_UUID, "function": "median"}]})
        assert bad["isError"] is True
        assert "totals" in SEARCH_DESCRIPTION and "ALL rows" in SEARCH_DESCRIPTION


async def test_repository_and_service_direct() -> None:
    repo = CosmeticRepository(backend_client(backend))
    assert ((await repo.schema(TOKEN)).columns[1].options or [])[0].label == "А"
    assert (await repo.row(TOKEN, UUID(str(ROW["uuid"])))).name == "Гель"
    with pytest.raises(ClientError, match="не найдено"):
        await repo.row(TOKEN, UUID(int=1))
    service = CosmeticReadService(repo, RequestToken())
    reset = request_token.set(TOKEN)
    try:
        rules = [SortRule(column=UUID(NULL_UUID), direction=SortDirection.ASC)]
        page = await service.search(FilterSpec(), rules, 50, 0)
        assert page.next_offset is None and page.total == 3
    finally:
        request_token.reset(reset)


async def test_inprocess_lists_new_tools() -> None:
    async with Client(main.mcp) as client:
        names = {t.name for t in (await client.list_tools()).tools}
        assert {"get_table_schema", "list_cosmetics", "search_cosmetics", "get_cosmetic"} <= names
        assert "panlab://schema" in [str(r.uri) for r in (await client.list_resources()).resources]
    assert PROFILE
