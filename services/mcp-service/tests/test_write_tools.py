import json
import re
from pathlib import Path

import httpx2
import pytest

from api.formulas import GUIDE_URI
from core.entities import ColumnType, GuideTopic
from core.exceptions import ClientError
from depends import utils
from utils.guides import GuideFiles

from .test_service import TOKEN, ok_handler, rpc, running
from .test_service import call as post

PATH = f"/t/{TOKEN}/mcp"
ROW = "6f1c1c1e-0000-4000-8000-000000000010"
COLUMN = "6f1c1c1e-0000-4000-8000-000000000003"
OPTION = "6f1c1c1e-0000-4000-8000-000000000020"
GUIDES_DIR = Path(__file__).resolve().parents[3] / "docs" / "instructions"
GUIDE = GUIDES_DIR / "formulas.md"
EMPTY = httpx2.Response(204)
VALID = {"valid": True, "errors": [], "preview": [{"uuid": ROW, "name": "Гель", "value": 2}]}
BAD = {"valid": False, "errors": ["Исходная колонка не найдена"], "preview": []}
SCHEMA = {
    "columns": [
        {
            "uuid": COLUMN,
            "title": "Двойной",
            "type": "integer",
            "editable": False,
            "pinned": False,
            "multiple": None,
            "options": None,
            "formula": {"expression": "1", "revision": 3},
        },
        {
            "uuid": ROW,
            "title": "Объём",
            "type": "integer",
            "editable": True,
            "pinned": False,
            "multiple": None,
            "options": None,
            "formula": None,
        },
    ]
}


class Recorder:
    """Подмена backend: запоминает запросы и отвечает по таблице путей."""

    def __init__(self, answers: dict[tuple[str, str], httpx2.Response]) -> None:
        self.answers = answers
        self.seen: list[tuple[str, str, dict | None]] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        assert request.headers["X-Integration-Token"] == TOKEN
        if request.url.path == "/api/integrations/me":
            return ok_handler(request)
        body = json.loads(request.content) if request.content else None
        self.seen.append((request.method, request.url.path.removeprefix("/api/integrations/cosmetics"), body))
        return self.answers.get((request.method, request.url.path.removeprefix("/api/integrations/cosmetics")), EMPTY)


async def tool(http, name: str, arguments: dict) -> dict:
    return (await post(http, PATH, rpc("tools/call", {"name": name, "arguments": arguments}))).json()["result"]


def data(result: dict) -> dict:
    assert not result.get("isError"), result
    return json.loads(result["content"][0]["text"])


async def test_row_tools(monkeypatch) -> None:
    recorder = Recorder({("POST", "/rows"): httpx2.Response(200, json={"uuid": ROW})})
    async with running(monkeypatch) as http:
        http.state["handler"] = recorder
        assert data(await tool(http, "create_cosmetic", {"name": "Гель"})) == {"uuid": ROW}
        assert data(await tool(http, "rename_cosmetic", {"row": ROW, "name": "Крем"})) == {"ok": True}
        for column, value in ((COLUMN, 5), (COLUMN, None), (COLUMN, [OPTION]), (COLUMN, "x"), (COLUMN, 1.5)):
            assert data(await tool(http, "update_cosmetic_cell", {"row": ROW, "column": column, "value": value}))
        assert data(await tool(http, "delete_cosmetic", {"row": ROW})) == {"ok": True}
    assert recorder.seen[0] == ("POST", "/rows", {"name": "Гель"})
    assert recorder.seen[1] == ("POST", f"/rows/{ROW}", {"name": "Крем"})
    assert recorder.seen[2] == ("POST", f"/rows/{ROW}/cells/{COLUMN}", {"value": 5})
    assert recorder.seen[3][2] == {"value": None}
    assert recorder.seen[4][2] == {"value": [OPTION]}
    assert recorder.seen[-1] == ("DELETE", f"/rows/{ROW}", None)


async def test_column_tools(monkeypatch) -> None:
    options = {"options": [{"uuid": OPTION, "label": "Бэ"}]}
    recorder = Recorder(
        {
            ("POST", "/columns"): httpx2.Response(200, json={"uuid": COLUMN}),
            ("POST", f"/columns/{COLUMN}/options"): httpx2.Response(200, json=options),
        }
    )
    async with running(monkeypatch) as http:
        http.state["handler"] = recorder
        created = await tool(
            http,
            "create_column",
            {"title": "Зона", "type": "dictionary", "multiple": True, "options": [{"label": "А"}]},
        )
        assert data(created) == {"uuid": COLUMN}
        assert data(await tool(http, "update_column", {"column": COLUMN, "changes": {"fill": None}})) == {"ok": True}
        assert data(await tool(http, "update_column", {"column": COLUMN, "changes": {"title": "Новая"}}))
        assert data(await tool(http, "reorder_columns", {"uuids": [COLUMN, ROW]})) == {"ok": True}
        assert data(await tool(http, "pin_column", {"column": COLUMN, "pinned": True})) == {"ok": True}
        result = await tool(
            http, "set_dictionary_options", {"column": COLUMN, "options": [{"uuid": OPTION, "label": "Бэ"}]}
        )
        assert data(result) == {"options": [{"uuid": OPTION, "label": "Бэ"}]}
        assert data(await tool(http, "delete_column", {"column": COLUMN})) == {"ok": True}
    sent = {(method, path): body for method, path, body in recorder.seen}
    assert recorder.seen[0][2] == {
        "title": "Зона",
        "type": "dictionary",
        "editable": True,
        "multiple": True,
        "options": [{"label": "А", "uuid": None}],
        "fill": None,
        "hint": "",
    }
    assert recorder.seen[1][2] == {"fill": None} and recorder.seen[2][2] == {"title": "Новая"}
    assert sent[("POST", "/columns/order")] == {"uuids": [COLUMN, ROW]}
    assert sent[("POST", f"/columns/{COLUMN}/pin")] == {"pinned": True}
    assert recorder.seen[-1] == ("DELETE", f"/columns/{COLUMN}", None)


async def test_backend_errors_become_tool_errors(monkeypatch) -> None:
    text = "Формульную ячейку нельзя изменить напрямую"
    async with running(monkeypatch) as http:
        http.state["handler"] = lambda request: httpx2.Response(400, json={"detail": text})
        for name, arguments in (
            ("update_cosmetic_cell", {"row": ROW, "column": COLUMN, "value": 1}),
            ("delete_column", {"column": COLUMN}),
            ("create_column", {"title": "x", "type": "text"}),
        ):
            failed = await tool(http, name, arguments)
            assert failed["isError"] is True and failed["content"][0]["text"].endswith(text)
        invalid = await tool(http, "create_column", {"title": "x", "type": "nope"})
        assert invalid["isError"] is True
        http.state["handler"] = lambda request: httpx2.Response(401, json={"detail": "x"})
        denied = await tool(http, "create_cosmetic", {"name": "x"})
        assert denied["isError"] is True and "недействителен" in denied["content"][0]["text"]


async def test_formula_tools(monkeypatch) -> None:
    answers = {
        ("POST", "/formulas/validate"): httpx2.Response(200, json=VALID),
        ("POST", "/columns/formula"): httpx2.Response(200, json={"uuid": COLUMN}),
    }
    recorder = Recorder(answers)
    async with running(monkeypatch) as http:
        http.state["handler"] = recorder
        assert data(await tool(http, "validate_formula", {"expression": "1", "type": "integer"})) == dict(
            VALID, aggregates=[], dependencies=[], warnings=[]
        )
        created = data(
            await tool(http, "create_formula_column", {"title": "Два", "type": "integer", "expression": "1"})
        )
        assert created["saved"] is True and created["uuid"] == COLUMN and created["warnings"] == []
        answers[("POST", "/formulas/validate")] = httpx2.Response(200, json=BAD)
        refused = data(
            await tool(http, "create_formula_column", {"title": "Два", "type": "integer", "expression": "x"})
        )
        assert refused == {
            "saved": False,
            "uuid": None,
            "errors": BAD["errors"],
            "warnings": [],
            "preview": [],
            "aggregates": [],
            "dependencies": [],
        }
    assert [path for _, path, _ in recorder.seen].count("/columns/formula") == 1


async def test_formula_aggregates_are_passed_through(monkeypatch) -> None:
    aggregate = {"expression": 'sum(col("Цена"))', "value": 40, "issue": None}
    valid = dict(VALID, aggregates=[aggregate])
    recorder = Recorder(
        {
            ("POST", "/formulas/validate"): httpx2.Response(200, json=valid),
            ("POST", "/columns/formula"): httpx2.Response(200, json={"uuid": COLUMN}),
        }
    )
    async with running(monkeypatch) as http:
        http.state["handler"] = recorder
        checked = data(await tool(http, "validate_formula", {"expression": "1", "type": "decimal"}))
        assert checked["aggregates"] == [aggregate]
        created = data(await tool(http, "create_formula_column", {"title": "Т", "type": "decimal", "expression": "1"}))
        assert created["aggregates"] == [aggregate]


async def test_formula_dependencies_and_warnings_are_passed_through(monkeypatch) -> None:
    dependency = {"uuid": COLUMN, "title": "За мл", "formula": True}
    valid = dict(
        VALID, dependencies=[dependency], warnings=["Формула зависит от «За мл», которая даёт ошибку на 1 строках"]
    )
    recorder = Recorder(
        {
            ("POST", "/formulas/validate"): httpx2.Response(200, json=valid),
            ("POST", "/columns/formula"): httpx2.Response(200, json={"uuid": COLUMN}),
        }
    )
    async with running(monkeypatch) as http:
        http.state["handler"] = recorder
        checked = data(await tool(http, "validate_formula", {"expression": "1", "type": "decimal"}))
        assert checked["dependencies"] == [dependency] and checked["warnings"] == valid["warnings"]
        created = data(await tool(http, "create_formula_column", {"title": "Т", "type": "decimal", "expression": "1"}))
        assert created["dependencies"] == [dependency] and created["warnings"] == valid["warnings"]


async def test_formula_with_row_errors_is_saved_with_warnings(monkeypatch) -> None:
    partial = {"valid": False, "errors": ["«Б»: Деление на ноль"], "preview": VALID["preview"]}
    recorder = Recorder(
        {
            ("POST", "/formulas/validate"): httpx2.Response(200, json=partial),
            ("POST", "/columns/formula"): httpx2.Response(200, json={"uuid": COLUMN}),
        }
    )
    async with running(monkeypatch) as http:
        http.state["handler"] = recorder
        result = data(
            await tool(http, "create_formula_column", {"title": "Д", "type": "decimal", "expression": "1/0"})
        )
    assert result["saved"] is True and result["warnings"] == ["«Б»: Деление на ноль"]


async def test_update_formula(monkeypatch) -> None:
    answers = {
        ("GET", "/schema"): httpx2.Response(200, json=SCHEMA),
        ("POST", "/formulas/validate"): httpx2.Response(200, json=VALID),
    }
    recorder = Recorder(answers)
    async with running(monkeypatch) as http:
        http.state["handler"] = recorder
        saved = data(await tool(http, "update_formula", {"column": COLUMN, "expression": "2"}))
        assert saved["saved"] is True and saved["uuid"] is None
        for column, text in ((ROW, "нет формулы"), ("6f1c1c1e-0000-4000-8000-0000000000ff", "не найдена")):
            failed = await tool(http, "update_formula", {"column": column, "expression": "2"})
            assert failed["isError"] is True and text in failed["content"][0]["text"]
        answers[("POST", "/formulas/validate")] = httpx2.Response(200, json=BAD)
        refused = data(await tool(http, "update_formula", {"column": COLUMN, "expression": "x"}))
        assert refused["saved"] is False and refused["errors"] == BAD["errors"]
    update = next(item for item in recorder.seen if item[1].endswith("/formula"))
    assert update[2] == {"expression": "2", "revision": 3}
    validation = next(item for item in recorder.seen if item[1] == "/formulas/validate")
    assert validation[2] == {"expression": "2", "type": "integer", "column": COLUMN}


async def test_catalog(monkeypatch) -> None:
    async with running(monkeypatch) as http:
        listed = (await post(http, PATH, rpc("tools/list"))).json()["result"]["tools"]
        by_name = {t["name"]: t for t in listed}
        destructive = {"delete_cosmetic", "delete_column"}
        writing = {
            "create_cosmetic",
            "rename_cosmetic",
            "update_cosmetic_cell",
            "create_column",
            "update_column",
            "reorder_columns",
            "pin_column",
            "set_dictionary_options",
            "create_formula_column",
            "update_formula",
        }
        for name in destructive | writing:
            assert by_name[name]["annotations"]["readOnlyHint"] is False
            assert by_name[name]["annotations"]["destructiveHint"] is (name in destructive)
        for name in ("validate_formula", "get_formula_guide", "get_guide"):
            assert by_name[name]["annotations"]["readOnlyHint"] is True
        for name in destructive:
            description = by_name[name]["description"]
            assert "explicitly" in description and "confirmation" in description
        cell = by_name["update_cosmetic_cell"]["description"]
        for kind in ColumnType:
            assert f"| {kind.value} |" in cell
        assert all(item["description"].isascii() for item in listed)
        prompts = (await post(http, PATH, rpc("prompts/list"))).json()["result"]["prompts"]
        assert {p["name"] for p in prompts} == {"fill_table", "create_formula_column_with_helpers", "cleanup_columns"}
        resources = (await post(http, PATH, rpc("resources/list"))).json()["result"]["resources"]
        assert {r["uri"] for r in resources} == {"panlab://schema", "panlab://guides", GUIDE_URI}
        templates = (await post(http, PATH, rpc("resources/templates/list"))).json()["result"]["resourceTemplates"]
        assert {t["uriTemplate"] for t in templates} == {"panlab://guides/{topic}"}


async def test_prompt_mentions_existing_tools(monkeypatch) -> None:
    async with running(monkeypatch) as http:
        names = {t["name"] for t in (await post(http, PATH, rpc("tools/list"))).json()["result"]["tools"]}
        for prompt, arguments in (
            ("fill_table", {"task": "t"}),
            ("create_formula_column_with_helpers", {"goal": "g"}),
            ("cleanup_columns", {}),
        ):
            reply = await post(http, PATH, rpc("prompts/get", {"name": prompt, "arguments": arguments}))
            text = reply.json()["result"]["messages"][0]["content"]["text"]
            mentioned = set(re.findall(r"\b(?:[a-z]+)_(?:[a-z_]+)\b", text))
            assert mentioned and mentioned <= names | {"workspace_uuid"}, mentioned - names


async def test_guide_matches_file(monkeypatch) -> None:
    expected = GUIDE.read_text(encoding="utf-8")
    monkeypatch.setenv("GUIDES_DIR", str(GUIDES_DIR))
    utils.get_settings.cache_clear()
    async with running(monkeypatch) as http:
        try:
            tool_result = await tool(http, "get_formula_guide", {})
            assert tool_result["content"][0]["text"] == expected
            resource = await post(http, PATH, rpc("resources/read", {"uri": GUIDE_URI}))
            assert resource.json()["result"]["contents"][0]["text"] == expected
        finally:
            utils.get_settings.cache_clear()


def test_guide_file_errors(tmp_path) -> None:
    assert GuideFiles(str(GUIDES_DIR)).text(GuideTopic.FORMULAS) == GUIDE.read_text(encoding="utf-8")
    with pytest.raises(ClientError, match="недоступно"):
        GuideFiles(str(tmp_path)).text(GuideTopic.FORMULAS)


BATCH_OK = {
    "dry_run": False,
    "results": [
        {
            "index": 0,
            "op": "create_rows",
            "created": [ROW],
            "affected": None,
            "samples": [],
            "options": [],
        }
    ],
}


async def test_batch_tools(monkeypatch) -> None:
    ok = httpx2.Response(200, json=BATCH_OK)
    rows = {"rows": [{"uuid": ROW, "name": "Гель", "cells": {COLUMN: None}}]}
    recorder = Recorder(
        {
            ("POST", "/batch"): ok,
            ("POST", "/batch/destructive"): httpx2.Response(200, json={**BATCH_OK, "dry_run": True}),
            ("POST", "/rows/get"): httpx2.Response(200, json=rows),
        }
    )
    operations = [{"op": "create_rows", "rows": [{"name": "Гель", "cells": {COLUMN: 5}}]}]
    async with running(monkeypatch) as http:
        http.state["handler"] = recorder
        assert data(await tool(http, "apply_batch", {"operations": operations}))["results"][0]["created"] == [ROW]
        dry = {"operations": [{"op": "delete_rows", "rows": [ROW]}], "dry_run": True}
        assert data(await tool(http, "apply_destructive_batch", dry))["dry_run"] is True
        assert data(await tool(http, "get_cosmetics", {"rows": [ROW]}))["rows"][0]["name"] == "Гель"
        listed = (await post(http, PATH, rpc("tools/list"))).json()["result"]["tools"]
    assert recorder.seen[0] == ("POST", "/batch", {"operations": operations, "dry_run": False})
    assert recorder.seen[1][1] == "/batch/destructive" and (recorder.seen[1][2] or {})["dry_run"] is True
    assert recorder.seen[2] == ("POST", "/rows/get", {"rows": [ROW]})
    hints = {item["name"]: item["annotations"] for item in listed}
    assert hints["apply_batch"]["destructiveHint"] is False and hints["apply_batch"]["readOnlyHint"] is False
    assert hints["apply_destructive_batch"]["destructiveHint"] is True
    assert hints["get_cosmetics"]["readOnlyHint"] is True


async def test_batch_error_keeps_index(monkeypatch) -> None:
    text = "Операция #3 (create_rows): Колонка не найдена"
    async with running(monkeypatch) as http:
        http.state["handler"] = lambda request: httpx2.Response(400, json={"detail": text})
        result = await tool(http, "apply_batch", {"operations": [{"op": "create_rows", "rows": []}]})
    assert result["isError"] and text in result["content"][0]["text"]


def test_batch_guide_is_published() -> None:
    assert (GUIDES_DIR / "batch.md").is_file()
    assert GuideTopic.BATCH in GuideTopic
