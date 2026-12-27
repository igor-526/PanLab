import json

import httpx2

from .test_read_tools import COLUMN_SELECTION_TOOLS, NULL_UUID
from .test_service import TOKEN, rpc, running
from .test_service import call as post
from .test_workspaces import EXTRA
from .test_write_tools import COLUMN, PATH, ROW, data, tool

ROOT = "/api/integrations/cosmetics"
PRESET = "6f1c1c1e-0000-4000-8000-000000000040"
ENTRY = {"uuid": PRESET, "name": "Подборка"}
FILTER = {
    "groups": [
        {
            "logic": None,
            "conditions": [{"logic": None, "column": NULL_UUID, "operator": "contains", "value": "Крем"}],
        }
    ]
}
TOTALS = [{"column": COLUMN, "function": "count_empty"}, {"column": NULL_UUID, "function": "count_false"}]
SNAPSHOT = {
    "filter": FILTER,
    "sort": [{"column": NULL_UUID, "direction": "asc"}],
    "column_uuids": [],
    "totals": TOTALS,
}
TARGET = {"workspace_uuid": EXTRA}
REF = {"preset_id": PRESET, **TARGET}


async def test_preset_crud(monkeypatch) -> None:
    seen = []

    def backend(request: httpx2.Request) -> httpx2.Response:
        assert request.headers["X-Integration-Token"] == TOKEN
        body = json.loads(request.content) if request.content else None
        action = request.method, request.url.path.removeprefix(ROOT)
        seen.append((*action, dict(request.url.params), body))
        match action:
            case "GET", "/presets":
                return httpx2.Response(200, json=[ENTRY])
            case "GET", _:
                return httpx2.Response(200, json={**ENTRY, **SNAPSHOT})
            case "POST", "/presets":
                return httpx2.Response(200, json={"uuid": PRESET})
            case "POST", _:
                return httpx2.Response(204)
            case "DELETE", _:
                return httpx2.Response(204)
            case _:
                raise AssertionError(action)

    async with running(monkeypatch) as http:
        http.state["handler"] = backend
        assert data(await tool(http, "list_filter_presets", {})) == {"presets": [ENTRY]}
        assert data(await tool(http, "get_filter_preset", REF)) == {**ENTRY, **SNAPSHOT}
        assert data(await tool(http, "create_filter_preset", {**SNAPSHOT, "name": ENTRY["name"], **TARGET})) == {
            "uuid": PRESET
        }
        assert data(await tool(http, "rename_filter_preset", {**REF, "name": "Новое имя"})) == {"ok": True}
        assert data(await tool(http, "delete_filter_preset", REF)) == {"ok": True}
        listed = (await post(http, PATH, rpc("tools/list"))).json()["result"]["tools"]

    item = f"/presets/{PRESET}"
    assert seen == [
        ("GET", "/presets", {}, None),
        ("GET", item, TARGET, None),
        ("POST", "/presets", TARGET, {"name": ENTRY["name"], **SNAPSHOT}),
        ("POST", item, TARGET, {"name": "Новое имя"}),
        ("DELETE", item, TARGET, None),
    ]
    tools = {entry["name"]: entry for entry in listed}
    for tool_name in {"list_filter_presets", "get_filter_preset"} | COLUMN_SELECTION_TOOLS:
        assert tools[tool_name]["annotations"]["readOnlyHint"]
    for tool_name in ("create_filter_preset", "rename_filter_preset", "delete_filter_preset"):
        assert tools[tool_name]["annotations"]["readOnlyHint"] is False
        assert tools[tool_name]["annotations"]["destructiveHint"] is (tool_name == "delete_filter_preset")


async def test_search_preset_pages_and_errors(monkeypatch) -> None:
    seen = []
    result_totals = [{**total, "value": index, "issue": None} for index, total in enumerate(TOTALS, 1)]

    def backend(request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content) if request.content else None
        seen.append((request.url.path, dict(request.url.params), body))
        if request.url.path.endswith(PRESET) or (body and body["pagination"]["offset"] == 2):
            return httpx2.Response(404, json={"detail": "Пресет не найден"})
        return httpx2.Response(
            200, json={"total": 2, "rows": [{"uuid": ROW, "name": "Крем", "cells": {}}], "totals": result_totals}
        )

    async with running(monkeypatch) as http:
        http.state["handler"] = backend
        for offset in range(2):
            reply = await tool(http, "search_cosmetics", {**SNAPSHOT, **REF, "limit": 1, "offset": offset})
            assert data(reply)["totals"] == result_totals
            assert data(reply)["next_offset"] == (1 if offset == 0 else None)
        for tool_name, arguments in (
            ("get_filter_preset", REF),
            ("rename_filter_preset", {**REF, "name": "Удалён"}),
            ("delete_filter_preset", REF),
            ("search_cosmetics", {**REF, "limit": 1, "offset": 2}),
        ):
            reply = await tool(http, tool_name, arguments)
            assert reply["isError"] and reply["content"][0]["text"].endswith("Пресет не найден")
        assert (await tool(http, "search_cosmetics", {"preset_id": "invalid"}))["isError"]

    assert seen == [
        (f"{ROOT}/query", TARGET, {"preset_id": PRESET, "pagination": {"offset": offset, "limit": 1}})
        for offset in (0, 1)
    ] + [
        (f"{ROOT}/presets/{PRESET}", TARGET, None),
        (f"{ROOT}/presets/{PRESET}", TARGET, {"name": "Удалён"}),
        (f"{ROOT}/presets/{PRESET}", TARGET, None),
        (f"{ROOT}/query", TARGET, {"preset_id": PRESET, "pagination": {"offset": 2, "limit": 1}}),
    ]
