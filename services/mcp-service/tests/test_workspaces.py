import json

import httpx2
import pytest

from .test_service import PROFILE, TOKEN, rpc, running
from .test_service import call as post
from .test_write_tools import COLUMN, OPTION, PATH, ROW, SCHEMA, VALID, data, tool

ROOT = "/api/integrations/workspaces"
PRIMARY = PROFILE["workspace_uuid"]
EXTRA = "6f1c1c1e-0000-4000-8000-000000000004"
PERSONAL = {"uuid": PRIMARY, "name": "Личное", "is_primary": True}
CREATED = {"uuid": EXTRA, "name": "Уход", "is_primary": False}
RENAMED = {**CREATED, "name": "Каталог"}


async def test_manage_workspaces(monkeypatch) -> None:
    answers = {
        ("GET", ROOT): httpx2.Response(200, json={"workspaces": [PERSONAL, RENAMED]}),
        ("POST", ROOT): httpx2.Response(200, json=CREATED),
        ("POST", f"{ROOT}/{EXTRA}"): httpx2.Response(200, json=RENAMED),
        ("POST", f"{ROOT}/{EXTRA}/primary"): httpx2.Response(204),
        ("DELETE", f"{ROOT}/{EXTRA}"): httpx2.Response(204),
        ("DELETE", f"{ROOT}/{PRIMARY}"): httpx2.Response(400, json={"detail": "Последний воркспейс"}),
    }
    seen = []

    def backend(request: httpx2.Request) -> httpx2.Response:
        assert request.headers["X-Integration-Token"] == TOKEN
        body = json.loads(request.content) if request.content else None
        seen.append((request.method, request.url.path, dict(request.url.params), body))
        return answers[(request.method, request.url.path)]

    async with running(monkeypatch) as http:
        http.state["handler"] = backend
        assert data(await tool(http, "create_workspace", {"name": "Уход"})) == CREATED
        assert data(await tool(http, "update_workspace", {"workspace_uuid": EXTRA, "name": "Каталог"})) == RENAMED
        assert data(await tool(http, "list_workspaces", {})) == {"workspaces": [PERSONAL, RENAMED]}
        assert data(await tool(http, "set_primary_workspace", {"workspace_uuid": EXTRA})) == {"ok": True}
        assert data(await tool(http, "delete_workspace", {"workspace_uuid": EXTRA, "replacement_uuid": PRIMARY})) == {
            "ok": True
        }
        refused = await tool(http, "delete_workspace", {"workspace_uuid": PRIMARY})
        assert refused["isError"] and refused["content"][0]["text"].endswith("Последний воркспейс")
        for name, arguments in (
            ("update_workspace", {"name": "Каталог"}),
            ("set_primary_workspace", {}),
            ("delete_workspace", {"replacement_uuid": PRIMARY}),
        ):
            assert (await tool(http, name, arguments))["isError"]
        listed = (await post(http, PATH, rpc("tools/list"))).json()["result"]["tools"]
    assert seen == [
        ("POST", ROOT, {}, {"name": "Уход"}),
        ("POST", f"{ROOT}/{EXTRA}", {}, {"name": "Каталог"}),
        ("GET", ROOT, {}, None),
        ("POST", f"{ROOT}/{EXTRA}/primary", {}, None),
        ("DELETE", f"{ROOT}/{EXTRA}", {"replacement_uuid": PRIMARY}, None),
        ("DELETE", f"{ROOT}/{PRIMARY}", {}, None),
    ]
    by_name = {item["name"]: item for item in listed}
    assert by_name["list_workspaces"]["annotations"]["readOnlyHint"]
    assert by_name["delete_workspace"]["annotations"]["destructiveHint"]
    assert by_name["delete_workspace"]["inputSchema"]["required"] == ["workspace_uuid"]
    assert "confirmation" in by_name["delete_workspace"]["description"]


@pytest.mark.parametrize(
    ("name", "arguments"),
    [
        ("get_table_schema", {}),
        ("list_cosmetics", {}),
        ("search_cosmetics", {}),
        ("get_cosmetic", {"row": ROW}),
        ("create_cosmetic", {"name": "Крем"}),
        ("rename_cosmetic", {"row": ROW, "name": "Крем"}),
        ("update_cosmetic_cell", {"row": ROW, "column": COLUMN, "value": [OPTION]}),
        ("delete_cosmetic", {"row": ROW}),
        ("create_column", {"title": "Бренд", "type": "text"}),
        ("update_column", {"column": COLUMN, "changes": {"title": "Объём"}}),
        ("delete_column", {"column": COLUMN}),
        ("reorder_columns", {"uuids": [COLUMN]}),
        ("pin_column", {"column": COLUMN, "pinned": True}),
        ("set_dictionary_options", {"column": COLUMN, "options": [{"label": "Лицо"}]}),
        ("validate_formula", {"expression": "1", "type": "integer"}),
        ("create_formula_column", {"title": "Два", "type": "integer", "expression": "1"}),
        ("update_formula", {"column": COLUMN, "expression": "1"}),
        ("apply_batch", {"operations": []}),
        ("apply_destructive_batch", {"operations": [], "dry_run": True}),
        ("get_cosmetics", {"rows": [ROW]}),
    ],
)
async def test_explicit_workspace_on_table_tools(monkeypatch, name, arguments) -> None:
    seen = []

    def backend(request: httpx2.Request) -> httpx2.Response:
        seen.append(dict(request.url.params))
        return httpx2.Response(400, json={"detail": "Воркспейс недоступен"})

    async with running(monkeypatch) as http:
        http.state["handler"] = backend
        refused = await tool(http, name, {**arguments, "workspace_uuid": EXTRA})
        assert refused["isError"] and refused["content"][0]["text"].endswith("Воркспейс недоступен")
    assert seen == [{"workspace_uuid": EXTRA}]


async def test_workspace_target_applies_to_one_call(monkeypatch) -> None:
    seen = []

    def backend(request: httpx2.Request) -> httpx2.Response:
        seen.append(dict(request.url.params))
        return httpx2.Response(200, json=SCHEMA)

    async with running(monkeypatch) as http:
        http.state["handler"] = backend
        assert data(await tool(http, "get_table_schema", {"workspace_uuid": EXTRA})) == SCHEMA
        assert data(await tool(http, "get_table_schema", {})) == SCHEMA
        assert data(await tool(http, "get_table_schema", {"workspace_uuid": None})) == SCHEMA
    assert seen == [{"workspace_uuid": EXTRA}, {}, {}]


async def test_formula_update_scopes_all_requests(monkeypatch) -> None:
    seen = []
    responses = {
        "/schema": httpx2.Response(200, json=SCHEMA),
        "/formulas/validate": httpx2.Response(200, json=VALID),
        f"/columns/{COLUMN}/formula": httpx2.Response(204),
    }

    def backend(request: httpx2.Request) -> httpx2.Response:
        path = request.url.path.removeprefix("/api/integrations/cosmetics")
        seen.append((path, dict(request.url.params)))
        return responses[path]

    async with running(monkeypatch) as http:
        http.state["handler"] = backend
        result = await tool(http, "update_formula", {"column": COLUMN, "expression": "2", "workspace_uuid": EXTRA})
        assert data(result)["saved"]
    assert seen == [(path, {"workspace_uuid": EXTRA}) for path in responses]


@pytest.mark.parametrize(
    ("name", "arguments", "steps"),
    [
        (
            "create_formula_column",
            {"title": "Два", "type": "integer", "expression": "2"},
            ["/formulas/validate", "/columns/formula"],
        ),
        (
            "update_formula",
            {"column": COLUMN, "expression": "2"},
            ["/schema", "/formulas/validate", f"/columns/{COLUMN}/formula"],
        ),
    ],
)
async def test_formula_write_keeps_workspace_if_primary_changes(monkeypatch, name, arguments, steps) -> None:
    primary = PRIMARY
    seen = []
    responses = {
        "/schema": httpx2.Response(200, json=SCHEMA),
        "/formulas/validate": httpx2.Response(200, json=VALID),
        "/columns/formula": httpx2.Response(200, json={"uuid": COLUMN}),
        f"/columns/{COLUMN}/formula": httpx2.Response(204),
    }

    def backend(request: httpx2.Request) -> httpx2.Response:
        nonlocal primary
        path = request.url.path.removeprefix("/api/integrations/cosmetics")
        seen.append((path, dict(request.url.params)))
        if path == "/api/integrations/me":
            return httpx2.Response(200, json={**PROFILE, "workspace_uuid": primary})
        primary = EXTRA
        return responses[path]

    async with running(monkeypatch) as http:
        http.state["handler"] = backend
        assert data(await tool(http, name, arguments))["saved"]
        assert data(await tool(http, name, arguments))["saved"]
    assert seen == [
        ("/api/integrations/me", {}),
        *((path, {"workspace_uuid": PRIMARY}) for path in steps),
        ("/api/integrations/me", {}),
        *((path, {"workspace_uuid": EXTRA}) for path in steps),
    ]
