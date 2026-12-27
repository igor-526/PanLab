import time
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest
from httpx2 import ASGITransport, AsyncClient
from sqlalchemy import func, insert, select
from sqlalchemy.exc import IntegrityError

import main
from models import cosmetic_columns, cosmetic_values, cosmetics
from repositories.cosmetic_column_repository import CosmeticColumnRepository
from repositories.cosmetic_repository import CosmeticRepository

ROOT = "/api/cosmetics"
NAME_UUID = "00000000-0000-0000-0000-000000000000"
REGISTER = "/api/auth/register"
ACCOUNT = dict(email="care@example.com", password="test-password", first_name="Иван", last_name="Иванов")
STYLE = dict(hint="", align="left", bold=False, italic=False, underline=False)
SETTINGS = dict(title="Объём, мл", type="integer", editable=True, header=STYLE, cell=STYLE, fill=None)
FORMULA_PREVIEW = ROOT + "/columns/formula-preview"


@pytest.fixture
async def client(db):
    async with db.begin() as conn:
        await conn.exec_driver_sql("PRAGMA foreign_keys=ON")
    async with AsyncClient(transport=ASGITransport(app=main.app), base_url="https://panlab.example") as http:
        error(await http.get(ROOT), 401)
        error(await http.post(ROOT + "/rows", json={"name": "Мыло"}), 401)
        error(await http.post(FORMULA_PREVIEW, json={"type": "integer", "expression": "1", "context": "x"}), 401)
        assert (await http.post(REGISTER, json=ACCOUNT)).status_code == 200
        yield http


def error(response, status=400):
    assert response.status_code == status
    data = response.json()
    assert set(data) == {"detail"} and isinstance(data["detail"], str)
    assert "внутренняя ошибка" not in data["detail"]
    return data["detail"]


async def change(client, path, data=None):
    response = await client.delete(path) if data is None else await client.post(path, json=data)
    assert response.status_code == 204 and not response.content, response.text


async def table(client):
    response = await client.get(ROOT)
    assert response.status_code == 200, response.text
    return response.json()


async def preview(client, name, **params):
    response = await client.get(ROOT + "/columns/preview", params={"name": name, **params})
    assert response.status_code == 200
    return response.json()["key"]


async def test_row_and_system_column(client):
    initial = await table(client)
    assert isinstance(initial["formula_context"], str) and initial["formula_context"]
    assert initial == {
        "formula_context": initial["formula_context"],
        "totals": [],
        "rows": [],
        "total": 0,
        "limit": 50,
        "offset": 0,
        "columns": [
            dict(
                SETTINGS,
                title="Наименование",
                type="text",
                uuid=str(UUID(int=0)),
                key="name",
                pinned=True,
                movable=False,
                configurable=False,
                filterable=True,
                sortable=True,
                operators=["equals", "contains", "regex"],
                multiple=None,
                options=None,
                formula=None,
            )
        ],
    }
    for name in [" ", "A" * 256, "\x00"]:
        error(await client.post(ROOT + "/rows", json={"name": name}))
    await change(client, ROOT + "/rows", {"name": "  Масло "})
    row = (await table(client))["rows"][0]
    path = ROOT + "/rows/" + row["uuid"]
    assert row == {"uuid": row["uuid"], "values": {"name": "Масло"}, "endpoints": {"name": path}, "formula_issues": {}}
    error(await client.post(path, json={"name": ""}))
    await change(client, path, {"name": "А" * 255})
    assert (await table(client))["rows"][0]["values"] == {"name": "А" * 255}
    main_path = ROOT + "/columns/" + initial["columns"][0]["uuid"]
    error(await client.delete(main_path))
    error(await client.post(main_path, json=SETTINGS))
    error(await client.post(main_path + "/pin", json={"pinned": False}))
    await change(client, path)
    assert await table(client) == initial


@pytest.mark.parametrize(
    "kind,value,bad",
    [
        ("text", "Полный текст" * 20, [123, False]),
        ("integer", 2**53 - 1, [1.2, True, "3", {}, [], 2**53, -(2**53)]),
        ("decimal", 0.75, ["1.2", False, 10**400]),
        ("boolean", False, ["false", 0, 1]),
        ("date", "2026-12-31", ["2026-02-29", "20261231", 2026]),
        ("time", "22:15", ["24:00", "22:15:00", "22:15+03:00"]),
        (
            "datetime",
            "2026-12-31T22:30:00Z",
            ["2026-12-31T22:15:00", "2026-12-31T22:15:00+03:00", "2026-02-30T22:15:00Z"],
        ),
    ],
)
async def test_values(client, kind, value, bad):
    await change(client, ROOT + "/columns", dict(SETTINGS, type=kind))
    await change(client, ROOT + "/rows", {"name": "Крем"})
    row = (await table(client))["rows"][0]
    assert row["values"]["obem_ml"] is None
    path = row["endpoints"]["obem_ml"]
    if kind == "decimal":
        await change(client, path, {"obem_ml": 10**40})
        assert (await table(client))["rows"][0]["values"]["obem_ml"] == 1e40
    if kind == "boolean":
        await change(client, path, {"obem_ml": True})
    await change(client, path, {"obem_ml": value})
    for wrong in bad:
        error(await client.post(path, json={"obem_ml": wrong}))
    error(await client.post(path, json={"obem_ml": value, "extra": value}))
    actual = (await table(client))["rows"][0]["values"]["obem_ml"]
    assert type(actual) is type(value) and actual == value
    await change(client, path, {"obem_ml": None})
    assert (await table(client))["rows"][0] == row


async def test_slug_and_config(client):
    assert await preview(client, "Объём, мл") == "obem_ml"
    assert await preview(client, "_ NAME!!") == "name_2"
    assert await preview(client, " __ !!! ") == "column"
    assert await preview(client, " -- 10% Щётка.  ") == "10_shchetka"
    for data in [
        dict(SETTINGS, fill="red"),
        dict(SETTINGS, title=" "),
        dict(SETTINGS, title="a" * 2049),
        dict(SETTINGS, editable="true"),
        dict(SETTINGS, header=dict(STYLE, align="top")),
    ]:
        error(await client.post(ROOT + "/columns", json=data))
    await change(client, ROOT + "/rows", {"name": "Крем"})
    await change(client, ROOT + "/columns", SETTINGS)
    assert await preview(client, "Объём мл") == "obem_ml_2"
    await change(client, ROOT + "/columns", dict(SETTINGS, title="Объём мл"))
    data = await table(client)
    a, b = data["columns"][1:]
    assert (a["key"], b["key"]) == ("obem_ml", "obem_ml_2")
    assert await preview(client, SETTINGS["title"], uuid=a["uuid"]) == "obem_ml"
    apath = ROOT + "/columns/" + a["uuid"]
    bpath = ROOT + "/columns/" + b["uuid"]
    error(await client.post(apath, json=dict(SETTINGS, type="text")))
    assert await table(client) == data
    row = data["rows"][0]
    for col, value in [(a, 50), (b, 75)]:
        path = row["endpoints"][col["key"]]
        assert path == ROOT + "/rows/" + row["uuid"] + "/cells/" + col["uuid"]
        await change(client, path, {col["key"]: value})
    error(await client.post(apath, json=dict(SETTINGS, type="decimal")))
    await change(client, apath, dict(SETTINGS, title="Объём упаковки, мл"))
    assert await preview(client, "Объём мл", uuid=b["uuid"]) == "obem_ml_2"
    await change(
        client,
        bpath,
        dict(
            SETTINGS,
            title="Объём мл",
            editable=False,
            fill="#aabbcc",
            header=dict(STYLE, hint="Литраж", bold=True, underline=True),
            cell=dict(STYLE, align="right", italic=True),
        ),
    )
    await change(client, ROOT + "/columns", SETTINGS)
    error(await client.post(row["endpoints"]["obem_ml"], json={"obem_ml": 80}))
    error(await client.post(row["endpoints"]["obem_ml_2"], json={"obem_ml_2": 15}))
    current = await table(client)
    updated = current["rows"][0]
    assert updated["values"] == {"name": "Крем", "obem_upakovki_ml": 50, "obem_ml_2": 75, "obem_ml": None}
    assert updated["endpoints"]["obem_upakovki_ml"] == row["endpoints"]["obem_ml"]
    assert "obem_ml_2" not in updated["endpoints"]
    item = current["columns"][2]
    assert item["header"] == dict(STYLE, hint="Литраж", bold=True, underline=True)
    assert item["cell"] == dict(STYLE, align="right", italic=True)
    assert item["fill"] == "#aabbcc" and item["uuid"] == b["uuid"]


async def test_order_pin_and_delete(client, db):
    for _ in range(2):
        await change(client, ROOT + "/rows", {"name": "Крем"})
        await change(client, ROOT + "/columns", SETTINGS)
    data = await table(client)
    rows = data["rows"]
    a, b = [c["uuid"] for c in data["columns"][1:]]
    for ids in [[a, a], [a], [], [str(UUID(int=0)), b]]:
        error(await client.post(ROOT + "/columns/order", json={"uuids": ids}))
    assert await table(client) == data
    for i, row in enumerate(rows):
        for key in ["obem_ml", "obem_ml_2"]:
            await change(client, row["endpoints"][key], {key: i})
    await change(client, ROOT + "/columns/" + a + "/pin", {"pinned": True})
    await change(client, ROOT + "/columns/order", {"uuids": [b, a]})
    columns = (await table(client))["columns"]
    assert [col["uuid"] for col in columns[1:]] == [b, a]
    assert columns[2]["pinned"] is True
    await change(client, ROOT + "/columns/" + a)
    await change(client, rows[0]["endpoints"]["name"])
    remaining = await table(client)
    assert remaining["columns"] == columns[:2]
    assert len(remaining["rows"]) == 1
    assert remaining["rows"][0]["values"] == {"name": "Крем", "obem_ml_2": 1}
    async with db.connect() as conn:
        assert await conn.scalar(select(func.count()).select_from(cosmetic_values)) == 1


async def test_isolation(client):
    await change(client, ROOT + "/rows", {"name": "Крем"})
    await change(client, ROOT + "/columns", SETTINGS)
    data = await table(client)
    row = data["rows"][0]
    column = data["columns"][1]["uuid"]
    row_path = row["endpoints"]["name"]
    path = ROOT + "/columns/" + column
    assert (await client.post(REGISTER, json=dict(ACCOUNT, email="other@example.com"))).status_code == 200
    assert not (await table(client))["rows"]
    await change(client, ROOT + "/columns", SETTINGS)
    own = await table(client)
    assert own["columns"][1]["key"] == "obem_ml"
    error(await client.post(row_path, json={"name": "Тест"}))
    error(await client.delete(row_path))
    error(await client.get(ROOT + "/columns/preview", params={"name": "Крем", "uuid": column}))
    error(await client.post(path, json=SETTINGS))
    error(await client.delete(path))
    error(await client.post(path + "/pin", json={"pinned": True}))
    error(await client.post(ROOT + "/columns/order", json={"uuids": [column]}))
    for col in [column, own["columns"][1]["uuid"]]:
        error(await client.post(row_path + "/cells/" + col, json={"obem_ml": 10}))
    assert await table(client) == own
    assert (
        await client.post("/api/auth/login", json={k: ACCOUNT[k] for k in ("email", "password")})
    ).status_code == 200
    assert await table(client) == data


async def test_storage_error(client, monkeypatch, caplog):
    monkeypatch.setattr(
        CosmeticRepository, "create", AsyncMock(side_effect=IntegrityError("internal sql", {}, Exception()))
    )
    response = await client.post(ROOT + "/rows", json={"name": "Крем"})
    assert response.status_code == 400
    assert response.json() == {"detail": "Произошла внутренняя ошибка. Попробуйте позже"}
    assert "IntegrityError" in caplog.text
    assert "internal sql" not in caplog.text


DICTIONARY = dict(SETTINGS, title="Зона", type="dictionary", multiple=True)


async def test_dictionary_settings(client):
    route = ROOT + "/columns"
    generated = {"label": "Я", "uuid": str(uuid4())}
    wrong_settings = [
        DICTIONARY,
        dict(DICTIONARY, options=[], multiple=None),
        dict(DICTIONARY, options=[], multiple="true"),
        dict(SETTINGS, multiple=False),
        dict(SETTINGS, options=[]),
        dict(DICTIONARY, options=[{"label": " "}]),
        dict(DICTIONARY, options=[{"label": "А\x00Б"}]),
        dict(DICTIONARY, options=[{"label": "  не ВЫБРАНО  "}]),
        dict(DICTIONARY, options=[{"label": " А "}, {"label": "а"}]),
        dict(DICTIONARY, options=[{"label": "Straße"}, {"label": "STRASSE"}]),
        dict(DICTIONARY, options=[{"label": "А", "uuid": "invalid"}]),
        dict(DICTIONARY, options=[generated]),
    ]
    for settings in wrong_settings:
        error(await client.post(route, json=settings))
    assert len((await table(client))["columns"]) == 1
    await change(client, route, dict(DICTIONARY, options=[], multiple=False))
    column = (await table(client))["columns"][1]
    assert column["options"] == [] and column["multiple"] is False
    endpoint = route + "/" + column["uuid"]
    await change(client, endpoint, dict(DICTIONARY, options=[{"label": "  А "}]))
    state = await table(client)
    option = state["columns"][1]["options"][0]
    assert option["label"] == "А" and UUID(option["uuid"]).version == 7
    error(await client.post(endpoint, json=dict(DICTIONARY, options=[option, dict(option, label="Б")])))
    error(await client.post(endpoint, json=dict(DICTIONARY, options=[generated])))
    assert await table(client) == state


async def test_dictionary_cell_value_and_isolation(client):
    route = ROOT + "/columns"
    await change(client, route, dict(DICTIONARY, options=[{"label": "А"}, {"label": "Б"}]))
    await change(client, route, dict(DICTIONARY, title="Кожа", options=[{"label": "В"}]))
    await change(client, ROOT + "/rows", {"name": "Крем"})
    state = await table(client)
    row = state["rows"][0]
    column, second = state["columns"][1:]
    a, b = [option["uuid"] for option in column["options"]]
    c = second["options"][0]["uuid"]
    endpoint = row["endpoints"]["zona"]
    assert row["values"]["zona"] is None
    await change(client, endpoint, {"zona": [b, a]})
    for value in [[], [a, a], "А", a, ["не UUID"], [c], [b, 3], [True]]:
        error(await client.post(endpoint, json={"zona": value}))
    assert (await table(client))["rows"][0]["values"]["zona"] == [a, b]
    await change(client, endpoint, {"zona": None})
    assert (await table(client))["rows"][0]["values"]["zona"] is None
    await change(client, endpoint, {"zona": [a]})
    column_path = route + "/" + column["uuid"]
    renamed = dict(DICTIONARY, title="Лицо", options=column["options"], multiple=False)
    await change(client, column_path, renamed)
    error(await client.post(endpoint, json={"zona": [b]}))
    error(await client.post(endpoint, json={"litso": [a, b]}))
    await change(client, endpoint, {"litso": [b]})
    await change(client, column_path, dict(renamed, editable=False))
    error(await client.post(endpoint, json={"litso": None}))
    state = await table(client)
    assert state["rows"][0]["values"]["litso"] == [b]
    assert "litso" not in state["rows"][0]["endpoints"]

    assert (await client.post(REGISTER, json=dict(ACCOUNT, email="other@example.com"))).status_code == 200
    error(await client.post(column_path, json=dict(renamed, options=[])))
    error(await client.post(endpoint, json={"litso": [a]}))
    assert not (await table(client))["rows"]
    assert (
        await client.post("/api/auth/login", json={key: ACCOUNT[key] for key in ("email", "password")})
    ).status_code == 200
    assert await table(client) == state
    client.cookies.clear()
    error(await client.post(endpoint, json={"litso": [a]}), 401)
    error(await client.post(column_path, json=renamed), 401)


async def test_dictionary_option_update_is_atomic(client, monkeypatch, db):
    route = ROOT + "/columns"
    await change(client, route, dict(DICTIONARY, options=[{"label": label} for label in ["А", "Б", "В"]]))
    await change(client, route, SETTINGS)
    for name in ["Масло", "Крем", "Тоник", "Сыворотка", "Лосьон"]:
        await change(client, ROOT + "/rows", {"name": name})
    state = await table(client)
    column = state["columns"][1]
    a, b, c = column["options"]
    for row, ids in zip(state["rows"], [[a, b], [b], [a, c], [c], []], strict=True):
        await change(client, row["endpoints"]["zona"], {"zona": [opt["uuid"] for opt in ids] or None})
        await change(client, row["endpoints"]["obem_ml"], {"obem_ml": 35})
    mixed = await table(client)
    endpoint = route + "/" + column["uuid"]
    renamed_c = dict(c, label="Второй")
    await change(client, endpoint, dict(DICTIONARY, options=[renamed_c, a, b]))
    reordered = await table(client)
    assert reordered["columns"][1]["options"] == [renamed_c, a, b]
    assert reordered["rows"][2]["values"]["zona"] == [c["uuid"], a["uuid"]]
    updated = dict(DICTIONARY, multiple=False, options=[renamed_c, a])
    with monkeypatch.context() as mock:
        mock.setattr(
            CosmeticColumnRepository, "update", AsyncMock(side_effect=IntegrityError("update", {}, Exception()))
        )
        reply = await client.post(endpoint, json=updated)
        assert reply.status_code == 400
        assert reply.json() == {"detail": "Произошла внутренняя ошибка. Попробуйте позже"}
    assert await table(client) == reordered
    await change(client, endpoint, updated)
    actual = (await table(client))["rows"]
    assert [row["values"]["zona"] for row in actual] == [None, None, [c["uuid"]], [c["uuid"]], None]
    assert [row["values"]["obem_ml"] for row in actual] == [35] * len(mixed["rows"])
    async with db.connect() as conn:
        assert await conn.scalar(select(func.count()).select_from(cosmetic_values)) == 7
    await change(client, endpoint, dict(updated, multiple=True))
    assert (await table(client))["rows"] == actual
    error(await client.post(actual[0]["endpoints"]["zona"], json={"zona": [b["uuid"]]}))


async def test_dictionary_remove_without_mode_change(client):
    route = ROOT + "/columns"
    await change(client, route, dict(DICTIONARY, options=[{"label": "А"}, {"label": "Б"}]))
    await change(client, ROOT + "/rows", {"name": "Крем"})
    state = await table(client)
    row = state["rows"][0]
    column = state["columns"][1]
    a, b = column["options"]
    await change(client, row["endpoints"]["zona"], {"zona": [a["uuid"], b["uuid"]]})
    await change(client, route + "/" + column["uuid"], dict(DICTIONARY, options=[b]))
    assert (await table(client))["rows"][0]["values"]["zona"] is None


def formula_settings(expression, context, *, result="integer", revision=None, title="Расчёт"):
    return dict(
        SETTINGS,
        title=title,
        type=result,
        editable=False,
        formula=dict(expression=expression, context=context, revision=revision),
    )


async def formula_preview(client, context, expression, **kwargs):
    return await client.post(
        FORMULA_PREVIEW,
        json={"type": "integer", "expression": expression, "context": context, **kwargs},
    )


async def test_formula_static_validation_and_preview_without_rows(client):
    route = ROOT + "/columns"
    initial = await table(client)
    context = initial["formula_context"]
    for bad in ['col("Нет такой колонки")', "2 +", '"текст"', 'date("2026-02-29")']:
        error(await formula_preview(client, context, bad))
        error(await client.post(route, json=formula_settings(bad, context)))
    error(await formula_preview(client, context, "2", revision=1))
    error(await formula_preview(client, context, "2", type="dictionary"))
    error(await formula_preview(client, context, "2", column=str(uuid4()), revision=1))
    error(await client.post(route, json=dict(formula_settings("2", context), editable=True)))
    assert (await formula_preview(client, context, 'ifelse(is_empty(col("Наименование")), 0, 42)')).json() == {
        "rows": [],
        "aggregates": [],
        "dependencies": [{"uuid": NAME_UUID, "title": "Наименование", "formula": False}],
        "warnings": [],
    }
    assert await table(client) == initial
    await change(client, route, formula_settings("42", context))
    result = await table(client)
    assert result["formula_context"] != context
    assert result["columns"][1]["formula"] == {"expression": "42", "revision": 1}
    assert result["columns"][1]["editable"] is False


async def test_formula_read_and_preview_use_current_row_values_without_persisting(client, db):
    route = ROOT + "/columns"
    for title in ["Цена", "Объём"]:
        await change(client, route, dict(SETTINGS, title=title))
    for i in range(7):
        await change(client, ROOT + "/rows", {"name": f"Крем {i}"})
    state = await table(client)
    context = state["formula_context"]
    expression = 'col("Цена") / col("Объём")'
    price, volume = [item["key"] for item in state["columns"][1:]]
    for row in state["rows"]:
        await change(client, row["endpoints"][price], {price: 120})
    for row, value in zip(state["rows"][:2], [40, 0], strict=True):
        await change(client, row["endpoints"][volume], {volume: value})
    before = await table(client)
    preview_result = await formula_preview(client, context, expression, type="decimal")
    assert preview_result.status_code == 200
    examples = preview_result.json()["rows"]
    assert [r["uuid"] for r in examples] == [r["uuid"] for r in before["rows"][:5]]
    assert [r["name"] for r in examples] == [r["values"]["name"] for r in before["rows"][:5]]
    assert [r["value"] for r in examples] == [3.0, None, None, None, None]
    assert examples[0]["issue"] is None
    assert examples[1]["issue"] == {"kind": "error", "message": "Деление на ноль"}
    assert examples[2]["issue"]["kind"] == "empty" and "Объём" in examples[2]["issue"]["message"]
    assert await table(client) == before

    await change(client, route, formula_settings(expression, context, result="decimal"))
    state = await table(client)
    formula = state["columns"][-1]
    for row, example in zip(state["rows"][:5], examples, strict=True):
        assert row["values"][formula["key"]] == example["value"]
        assert row["formula_issues"].get(formula["key"]) == example["issue"]
        assert formula["key"] not in row["endpoints"]
    first = state["rows"][0]
    detail = error(
        await client.post(f"{first['endpoints']['name']}/cells/{formula['uuid']}", json={formula["key"]: 999})
    )
    assert "формульную" in detail.casefold()
    await change(client, first["endpoints"][volume], {volume: 60})
    assert (await table(client))["rows"][0]["values"][formula["key"]] == 2.0
    await change(client, ROOT + "/rows", {"name": "Новое средство"})
    fresh = (await table(client))["rows"][-1]
    assert fresh["values"][formula["key"]] is None and fresh["formula_issues"][formula["key"]]["kind"] == "empty"
    async with db.connect() as conn:
        record = (
            await conn.execute(
                select(cosmetic_columns.c.formula_expression, cosmetic_columns.c.formula_revision).where(
                    cosmetic_columns.c.uuid == UUID(formula["uuid"])
                )
            )
        ).one()
        assert all(c["uuid"] in record.formula_expression for c in state["columns"][1:-1])
        assert "Цена" not in record.formula_expression and "Объём" not in record.formula_expression
        assert record.formula_revision == 1
        assert (
            await conn.scalar(
                select(func.count())
                .select_from(cosmetic_values)
                .where(cosmetic_values.c.column_uuid == UUID(formula["uuid"]))
            )
            == 0
        )


async def test_formula_binding_follows_rename_and_order_but_draft_context_is_checked(client):
    route = ROOT + "/columns"
    await change(client, route, dict(SETTINGS, title="Вес"))
    await change(client, route, dict(SETTINGS, title="Другой вес"))
    await change(client, ROOT + "/rows", {"name": "Крем"})
    state = await table(client)
    context = state["formula_context"]
    first, second = state["columns"][1:]
    row = state["rows"][0]
    for source, value in [(first, 2), (second, 90)]:
        await change(client, row["endpoints"][source["key"]], {source["key"]: value})
    expression = 'col("Вес") + 10'
    await change(client, route, formula_settings(expression, context))
    formula = (await table(client))["columns"][-1]
    form_route = f"{route}/{formula['uuid']}"
    first_route = f"{route}/{first['uuid']}"
    context = (await table(client))["formula_context"]
    await change(client, f"{route}/order", {"uuids": [formula["uuid"], second["uuid"], first["uuid"]]})
    await change(client, first_route + "/pin", {"pinned": True})
    assert (await table(client))["formula_context"] == context
    assert (await table(client))["rows"][0]["values"][formula["key"]] == 12
    await change(client, first_route, dict(SETTINGS, title="Другой вес"))
    after = await table(client)
    updated = after["formula_context"]
    assert updated != context
    assert after["rows"][0]["values"][formula["key"]] == 12
    stored = after["columns"][1]["formula"]["expression"]
    assert "Другой вес" in stored and first["uuid"] in stored
    assert "несколько" in error(await formula_preview(client, updated, 'col("Другой вес")'))
    assert "Исходные колонки" in error(
        await formula_preview(client, context, stored, column=formula["uuid"], revision=1)
    )
    assert "Исходные колонки" in error(
        await client.post(form_route, json=formula_settings(stored, context, revision=1))
    )
    assert "Расчёт" in error(await client.delete(first_route))
    assert await table(client) == after
    assert (await formula_preview(client, updated, stored, column=formula["uuid"], revision=1)).json()["rows"][0][
        "value"
    ] == 12
    await change(client, form_route, formula_settings(stored, updated, revision=1))
    await change(client, form_route)
    await change(client, first_route)


async def test_formula_revision_validation_and_workspace_isolation(client):
    route = ROOT + "/columns"
    await change(client, route, dict(SETTINGS, title="Цена"))
    initial = await table(client)
    source = initial["columns"][1]
    context = initial["formula_context"]
    await change(client, route, formula_settings('col("Цена")', context))
    formula = (await table(client))["columns"][-1]
    form_route = f"{route}/{formula['uuid']}"
    context = (await table(client))["formula_context"]
    error(await client.post(form_route, json=SETTINGS))
    error(await client.post(f"{route}/{source['uuid']}", json=formula_settings("2", context, revision=1)))
    error(await formula_preview(client, context, "2", column=source["uuid"], revision=1))
    error(await formula_preview(client, context, "2", type="decimal", column=formula["uuid"], revision=1))
    error(await formula_preview(client, context, "2", column=formula["uuid"], revision=True))
    await change(client, form_route, formula_settings("2", context, revision=1))
    saved = await table(client)
    assert saved["columns"][-1]["formula"] == {"revision": 2, "expression": "2"}
    for revision in [None, 0, 1, 3, -1]:
        error(await formula_preview(client, context, "7", column=formula["uuid"], revision=revision))
        error(await client.post(form_route, json=formula_settings("7", context, revision=revision)))
    error(await client.post(form_route, json=formula_settings('"ошибка"', context, revision=2)))
    checked = await formula_preview(client, context, "8", column=formula["uuid"], revision=2)
    assert checked.json()["rows"] == [] and checked.json()["aggregates"] == []
    assert await table(client) == saved

    assert (await client.post(REGISTER, json=dict(ACCOUNT, email="formula-isolation@example.com"))).status_code == 200
    await change(client, route, dict(SETTINGS, title="Цена"))
    other = await table(client)
    other_context = other["formula_context"]
    assert other_context != context
    error(await formula_preview(client, context, "2"))
    error(await formula_preview(client, other_context, "2", column=formula["uuid"], revision=2))
    explicit = f'col("Цена", "{source["uuid"]}")'
    error(await formula_preview(client, other_context, explicit))
    error(await client.post(route, json=formula_settings(explicit, other_context)))
    error(await client.post(form_route, json=formula_settings("12", other_context, revision=2)))
    error(await client.delete(form_route))
    assert await table(client) == other
    assert (
        await client.post("/api/auth/login", json={k: ACCOUNT[k] for k in ("email", "password")})
    ).status_code == 200
    assert await table(client) == saved


async def test_formula_editor_round_trip_after_long_source_title(client):
    route = ROOT + "/columns"
    await change(client, route, dict(SETTINGS, title="Цена"))
    initial = await table(client)
    source = initial["columns"][1]
    await change(client, route, formula_settings('col("Цена")', initial["formula_context"]))
    formula = (await table(client))["columns"][-1]
    # Название из знаков без ASCII-ключа может иметь большую длину, чем выражение.
    await change(client, f"{route}/{source['uuid']}", dict(SETTINGS, title="★" * 33000))
    current = await table(client)
    assert current["formula_context"] != initial["formula_context"]
    expression = current["columns"][-1]["formula"]["expression"]
    assert expression == f'col_id("{source["uuid"]}")'
    context = current["formula_context"]
    draft = await formula_preview(client, context, expression, column=formula["uuid"], revision=1)
    assert draft.status_code == 200 and draft.json()["rows"] == []
    await change(client, f"{route}/{formula['uuid']}", formula_settings(expression, context, revision=1))
    assert (await table(client))["columns"][-1]["formula"] == {"expression": expression, "revision": 2}


QUERY = ROOT + "/query"


async def query(client, *, groups=(), sort=(), **page):
    body = {"filter": {"groups": list(groups)}, "sort": list(sort)}
    if page:
        body["pagination"] = page
    return await client.post(QUERY, json=body)


def group(*conditions, logic=None):
    return {
        "logic": logic,
        "conditions": [
            dict(logic=c[3] if len(c) > 3 else None, column=c[0], operator=c[1], value=c[2]) for c in conditions
        ],
    }


async def names(client, **kwargs):
    response = await query(client, **kwargs)
    assert response.status_code == 200, response.text
    return [row["values"]["name"] for row in response.json()["rows"]]


async def seeded(client):
    """Таблица из пяти средств с колонками всех типов, справочником и формулой."""
    kinds = dict(num="integer", dec="decimal", flag="boolean", day="date", hour="time", moment="datetime")
    for title, kind in kinds.items():
        await change(client, ROOT + "/columns", dict(SETTINGS, title=title, type=kind))
    await change(client, ROOT + "/columns", dict(SETTINGS, title="text", type="text"))
    await change(
        client,
        ROOT + "/columns",
        dict(DICTIONARY, title="zone", options=[{"label": "А"}, {"label": "Б"}, {"label": "В"}]),
    )
    for name in ["Мыло", "крем", "Гель", "Тоник", "Пенка"]:
        await change(client, ROOT + "/rows", {"name": name})
    state = await table(client)
    cols = {c["title"]: c for c in state["columns"]}
    zone = {o["label"]: o["uuid"] for o in cols["zone"]["options"]}
    context = state["formula_context"]
    await change(client, ROOT + "/columns", formula_settings('col("num") * 2', context, title="double"))
    state = await table(client)
    cols = {c["title"]: c for c in state["columns"]}
    rows = {r["values"]["name"]: r for r in state["rows"]}
    data = {
        "Мыло": dict(
            num=5,
            dec=1.5,
            flag=True,
            day="2026-01-10",
            hour="09:30",
            moment="2026-01-10T09:30:00Z",
            text="Aqua 7",
            zone=[zone["А"]],
        ),
        "крем": dict(
            num=0,
            dec=2.5,
            flag=False,
            day="2026-02-10",
            hour="10:00",
            moment="2026-02-10T10:00:00Z",
            text="aqua",
            zone=[zone["Б"], zone["В"]],
        ),
        "Гель": dict(
            num=10,
            dec=-1,
            flag=False,
            day="2026-03-10",
            hour="23:59",
            moment="2026-03-10T23:59:00Z",
            text="Oil",
            zone=[zone["В"]],
        ),
        "Тоник": dict(num=5),
        "Пенка": dict(),
    }
    for name, values in data.items():
        for title, value in values.items():
            key = cols[title]["key"]
            await change(client, rows[name]["endpoints"][key], {key: value})
    return {t: c["uuid"] for t, c in cols.items()}, zone


async def test_pagination_defaults_bounds_and_stability(client):
    for index in range(120):
        await change(client, ROOT + "/rows", {"name": f"Средство {index:03}"})
    first = await table(client)
    assert (len(first["rows"]), first["total"], first["limit"], first["offset"]) == (50, 120, 50, 0)
    seen = []
    for offset in (0, 50, 100):
        response = await client.get(ROOT, params={"limit": 50, "offset": offset})
        seen += [row["uuid"] for row in response.json()["rows"]]
    assert len(seen) == len(set(seen)) == 120
    assert [row["uuid"] for row in first["rows"]] == seen[:50]
    assert len((await client.get(ROOT, params={"limit": 100})).json()["rows"]) == 100
    assert (await client.get(ROOT, params={"offset": 120})).json()["rows"] == []
    for params in [{"limit": 0}, {"limit": 101}, {"offset": -1}, {"limit": "x"}, {"offset": 2**40}]:
        error(await client.get(ROOT, params=params))
    for page in [{"limit": 0}, {"limit": 101}, {"offset": -1}]:
        error(await query(client, **page))
    # Одинаковые значения сортировки не теряются и не повторяются между страницами.
    await change(client, ROOT + "/rows", {"name": "Средство 000"})
    paged = []
    for offset in range(0, 121, 40):
        paged += await names(client, sort=[{"column": str(UUID(int=0)), "direction": "desc"}], limit=40, offset=offset)
    assert len(paged) == 121 and paged == sorted(paged, key=str.casefold, reverse=True)


async def test_filter_types_and_operators(client):
    c, zone = await seeded(client)
    name = str(UUID(int=0))

    async def found(*conditions):
        return await names(client, groups=[group(*conditions)])

    assert await found((name, "equals", "Мыло")) == ["Мыло"]
    assert await found((name, "contains", "ЕН")) == ["Пенка"]
    assert await found((c["text"], "equals", "aqua")) == ["крем"]
    assert await found((c["text"], "contains", "AQUA")) == ["Мыло", "крем"]
    assert await found((c["text"], "regex", r"\d$")) == ["Мыло"]
    assert await found((c["num"], "gt", 0)) == ["Мыло", "Гель", "Тоник"]
    assert await found((c["num"], "gte", 5)) == ["Мыло", "Гель", "Тоник"]
    assert await found((c["num"], "lt", 5)) == ["крем"]
    assert await found((c["num"], "lte", 5)) == ["Мыло", "крем", "Тоник"]
    assert await found((c["num"], "equals", 0)) == ["крем"]
    assert await found((c["dec"], "lt", 0)) == ["Гель"]
    assert await found((c["dec"], "gte", (1.5).__float__())) == ["Мыло", "крем"]
    assert await found((c["flag"], "is", False)) == ["крем", "Гель"]
    assert await found((c["flag"], "is", True)) == ["Мыло"]
    assert await found((c["day"], "gt", "2026-01-10")) == ["крем", "Гель"]
    assert await found((c["hour"], "lte", "10:00")) == ["Мыло", "крем"]
    assert await found((c["moment"], "equals", "2026-03-10T23:59:00Z")) == ["Гель"]
    assert await found((c["zone"], "in", [zone["В"]])) == ["крем", "Гель"]
    assert await found((c["zone"], "in", [zone["А"], zone["Б"]])) == ["Мыло", "крем"]
    assert await found((c["zone"], "not_in", [zone["В"]])) == ["Мыло", "Тоник", "Пенка"]
    assert await found((c["double"], "equals", 10)) == ["Мыло", "Тоник"]
    assert await found((c["double"], "gt", 10)) == ["Гель"]


async def test_filter_logic_groups_and_precedence(client):
    c, _ = await seeded(client)
    five = (c["num"], "equals", 5)
    flag = (c["flag"], "is", True)
    zero = (c["num"], "equals", 0)
    assert await names(client) == ["Мыло", "крем", "Гель", "Тоник", "Пенка"]
    both = group(five, flag + ("and",))
    assert await names(client, groups=[both]) == ["Мыло"]
    either = group(five, zero + ("or",))
    assert await names(client, groups=[either]) == ["Мыло", "крем", "Тоник"]
    # «И» приоритетнее «ИЛИ»: zero или (five и flag).
    mixed = group(zero, five + ("or",), flag + ("and",))
    assert await names(client, groups=[mixed]) == ["Мыло", "крем"]
    assert await names(client, groups=[group(five), group(zero, logic="and")]) == []
    assert await names(client, groups=[group(five), group(zero, logic="or")]) == ["Мыло", "крем", "Тоник"]
    assert await names(client, groups=[group(five), group(flag, logic="and")]) == ["Мыло"]
    for groups in [
        [group(five, flag)],
        [group(five, flag + ("and",)), group(zero)],
        [dict(group(five), logic="and")],
        [group(five, zero + ("and",)), dict(group(five), logic=None)],
    ]:
        error(await query(client, groups=groups))
    error(await query(client, groups=[{"logic": None, "conditions": []}]))
    error(await query(client, groups=[group(five)] * 11))
    error(await query(client, groups=[group(*[five] * 21)]))


async def test_empty_values_and_invalid_conditions(client):
    c, zone = await seeded(client)
    assert await names(client, groups=[group((c["num"], "lt", 100))]) == ["Мыло", "крем", "Гель", "Тоник"]
    assert await names(client, groups=[group((c["zone"], "not_in", [zone["А"]]))]) == [
        "крем",
        "Гель",
        "Тоник",
        "Пенка",
    ]
    assert await names(client, groups=[group((c["flag"], "is", False))]) == ["крем", "Гель"]
    bad = [
        (c["num"], "contains", "1"),
        (c["num"], "gt", "1"),
        (c["num"], "gt", 1.5),
        (c["num"], "gt", True),
        (c["dec"], "gt", "1"),
        (c["flag"], "is", "true"),
        (c["flag"], "equals", True),
        (c["day"], "gt", "2026-02-30"),
        (c["day"], "gt", "20260101"),
        (c["hour"], "gt", "10:00:00"),
        (c["moment"], "gt", "2026-01-01T10:00:00"),
        (c["moment"], "gt", "2026-13-01T10:00:00Z"),
        (c["moment"], "gt", 5),
        (c["text"], "equals", 5),
        (c["text"], "regex", "("),
        (c["text"], "regex", "a" * 257),
        (c["zone"], "in", []),
        (c["zone"], "in", ["x"]),
        (c["zone"], "in", [str(uuid4())]),
        (c["zone"], "in", [zone["А"], zone["А"]]),
        (c["zone"], "in", zone["А"]),
        (c["zone"], "equals", [zone["А"]]),
        (str(uuid4()), "equals", "a"),
    ]
    for item in bad:
        error(await query(client, groups=[group(item)]))
    error(await client.post(QUERY, json={"filter": {"groups": []}, "sort": [], "extra": 1}))
    error(await client.post(QUERY, json={"sort": [{"column": c["num"], "direction": "up"}]}))


async def test_sorting(client):
    c, zone = await seeded(client)
    name = str(UUID(int=0))

    async def order(column, direction="asc", *more):
        rules = [{"column": column, "direction": direction}, *more]
        return await names(client, sort=rules)

    assert await order(name) == ["Гель", "крем", "Мыло", "Пенка", "Тоник"]
    assert await order(name, "desc") == ["Тоник", "Пенка", "Мыло", "крем", "Гель"]
    # Пустые значения всегда в конце, при равных значениях порядок по UUID строки.
    ascending = await order(c["num"])
    assert ascending[0] == "крем" and set(ascending[1:3]) == {"Мыло", "Тоник"} and ascending[-1] == "Пенка"
    assert (await order(c["num"], "desc"))[0] == "Гель"
    assert (await order(c["num"], "desc"))[-1] == "Пенка"
    assert (await order(c["dec"]))[:3] == ["Гель", "Мыло", "крем"]
    assert (await order(c["dec"], "desc"))[:3] == ["крем", "Мыло", "Гель"]
    assert (await order(c["flag"]))[:3] == ["крем", "Гель", "Мыло"]
    assert (await order(c["day"], "desc"))[:3] == ["Гель", "крем", "Мыло"]
    assert (await order(c["hour"]))[:3] == ["Мыло", "крем", "Гель"]
    assert (await order(c["moment"], "desc"))[:3] == ["Гель", "крем", "Мыло"]
    assert (await order(c["text"]))[:3] == ["крем", "Мыло", "Гель"]
    assert (await order(c["zone"]))[:3] == ["Мыло", "крем", "Гель"]
    assert (await order(c["zone"], "desc"))[:3] == ["Гель", "крем", "Мыло"]
    doubled = await order(c["double"], "desc")
    assert doubled[0] == "Гель" and set(doubled[1:3]) == {"Мыло", "Тоник"}
    two = await order(c["flag"], "asc", {"column": c["dec"], "direction": "desc"})
    assert two[:3] == ["крем", "Гель", "Мыло"]
    filtered = await names(
        client,
        groups=[group((c["num"], "gte", 0))],
        sort=[{"column": c["dec"], "direction": "desc"}],
        limit=2,
        offset=1,
    )
    assert filtered == ["Мыло", "Гель"]
    response = await query(client, groups=[group((c["num"], "gte", 0))], limit=2, offset=1)
    assert response.json()["total"] == 4 and (response.json()["limit"], response.json()["offset"]) == (2, 1)
    same = {"column": c["num"], "direction": "asc"}
    error(await query(client, sort=[same, dict(same, direction="desc")]))
    error(await query(client, sort=[dict(same, column=str(uuid4()))]))
    error(await query(client, sort=[dict(same, column=name)] * 2))
    error(await client.post(QUERY, json={"sort": [same] * 6}))


async def test_query_isolation_and_auth(client):
    c, _ = await seeded(client)
    async with AsyncClient(transport=ASGITransport(app=main.app), base_url="https://panlab.example") as other:
        error(await other.post(QUERY, json={}), 401)
        other_account = dict(ACCOUNT, email="other@example.com")
        assert (await other.post(REGISTER, json=other_account)).status_code == 200
        await change(other, ROOT + "/rows", {"name": "Чужое"})
        assert await names(other) == ["Чужое"]
        error(await query(other, groups=[group((c["num"], "gt", 0))]))
        error(await query(other, sort=[{"column": c["num"], "direction": "asc"}]))
    assert "Чужое" not in await names(client)


async def test_operators_exposed_per_type(client):
    await seeded(client)
    columns = {item["title"]: item for item in (await table(client))["columns"]}
    assert columns["num"]["operators"] == ["gt", "gte", "lt", "lte", "equals"]
    assert columns["flag"]["operators"] == ["is"]
    assert columns["zone"]["operators"] == ["in", "not_in"]
    assert columns["double"]["operators"] == ["gt", "gte", "lt", "lte", "equals"]
    assert all(item["filterable"] and item["sortable"] for item in columns.values())


async def aggregate_table(client):
    route = ROOT + "/columns"
    await change(client, route, dict(SETTINGS, title="Цена", type="decimal"))
    for i in range(4):
        await change(client, ROOT + "/rows", {"name": f"Крем {i}"})
    state = await table(client)
    key = state["columns"][1]["key"]
    for row, price in zip(state["rows"], [10, 30, None, 60], strict=True):
        if price is not None:
            await change(client, row["endpoints"][key], {key: price})
    context = state["formula_context"]
    await change(
        client, route, formula_settings('col("Цена") / sum(col("Цена"))', context, result="decimal", title="Доля")
    )
    return key


def one_condition(operator, value, column):
    condition = {"logic": None, "column": column, "operator": operator, "value": value}
    return {"filter": {"groups": [{"logic": None, "conditions": [condition]}]}}


async def run_query(client, body):
    response = await client.post(ROOT + "/query", json=body)
    assert response.status_code == 200, response.text
    return response.json()


async def test_aggregate_scope_follows_filter_not_page_or_sort(client):
    key = await aggregate_table(client)
    state = await table(client)
    share = state["columns"][-1]
    assert share["filterable"] is False and share["sortable"] is True and share["operators"] == []
    values = [r["values"][share["key"]] for r in state["rows"]]
    assert values[:2] == [0.1, 0.3] and values[2] is None and values[3] == 0.6
    assert state["rows"][2]["formula_issues"][share["key"]]["kind"] == "empty"
    descending = [{"column": share["uuid"], "direction": "desc"}]
    first = await run_query(client, {"pagination": {"limit": 1}, "sort": descending})
    assert first["rows"][0]["values"][share["key"]] == 0.6 and first["total"] == 4
    last = await run_query(client, {"pagination": {"limit": 1, "offset": 3}, "sort": descending})
    assert last["rows"][0]["values"][share["key"]] is None
    price = state["columns"][1]["uuid"]
    filtered = await run_query(client, one_condition("lte", 30, price))
    assert filtered["total"] == 2
    assert [r["values"][share["key"]] for r in filtered["rows"]] == [0.25, 0.75]
    detail = error(await client.post(ROOT + "/query", json=one_condition("gt", 0, share["uuid"])))
    assert "Колонка для фильтра" in detail
    await change(client, state["rows"][0]["endpoints"][key], {key: 100})
    assert (await table(client))["rows"][0]["values"][share["key"]] == 100 / 190


async def test_totals_require_filter_and_cover_all_rows(client):
    await aggregate_table(client)
    state = await table(client)
    price = state["columns"][1]["uuid"]
    share = state["columns"][-1]["uuid"]
    body = dict(one_condition("gte", 10, price), pagination={"limit": 1})
    sums = {"column": price, "function": "sum"}
    count = {"column": price, "function": "count"}
    avg = {"column": price, "function": "avg"}
    result = await run_query(client, dict(body, totals=[sums, count, avg]))
    assert result["total"] == 3 and len(result["rows"]) == 1
    assert [(t["function"], t["value"]) for t in result["totals"]] == [("sum", 100), ("count", 3), ("avg", 100 / 3)]
    empty = await run_query(client, dict(one_condition("gt", 1000, price), totals=[sums, avg]))
    assert [(t["value"], t["issue"]["kind"] if t["issue"] else None) for t in empty["totals"]] == [
        (0, None),
        (None, "empty"),
    ]
    assert "только при активном фильтре" in error(await client.post(ROOT + "/query", json={"totals": [sums]}))
    assert (await run_query(client, body))["totals"] == []
    for bad in (
        [{"column": share, "function": "sum"}],
        [{"column": price, "function": "count_true"}],
        [{"column": str(uuid4()), "function": "sum"}],
        [sums, sums],
    ):
        error(await client.post(ROOT + "/query", json=dict(body, totals=bad)))


async def test_aggregate_preview_and_dependency(client):
    await aggregate_table(client)
    state = await table(client)
    context = state["formula_context"]
    result = await formula_preview(client, context, 'sum(col("Цена"))', type="decimal")
    assert result.status_code == 200
    data = result.json()
    assert data["aggregates"] == [{"expression": 'sum(col("Цена"))', "value": 100, "issue": None}]
    assert len(data["rows"]) == 4 and all(r["value"] == 100 for r in data["rows"])
    assert (await formula_preview(client, context, "1")).json()["aggregates"] == []
    error(await formula_preview(client, context, 'sum(col("Наименование"))', type="decimal"))
    assert await table(client) == state
    assert "Доля" in error(await client.delete(ROOT + f"/columns/{state['columns'][1]['uuid']}"))


async def test_aggregate_read_is_fast_on_1000_rows(client, db):
    route = ROOT + "/columns"
    await change(client, route, dict(SETTINGS, title="Цена", type="decimal"))
    await change(client, ROOT + "/rows", {"name": "Первое"})
    context = (await table(client))["formula_context"]
    async with db.begin() as conn:
        workspace = (await conn.execute(select(cosmetics.c.workspace_uuid))).scalar_one()
        await conn.execute(
            insert(cosmetics),
            [{"workspace_uuid": workspace, "uuid": uuid4(), "name": f"Строка {i}"} for i in range(999)],
        )
    for index, expression in enumerate(['sum(col("Цена"))', 'count(col("Цена"))', 'max(col("Цена"))']):
        await change(client, route, formula_settings(expression, context, result="decimal", title=f"А{index}"))
        context = (await table(client))["formula_context"]
    started = time.perf_counter()
    result = await client.post(ROOT + "/query", json={"pagination": {"limit": 100}})
    elapsed = time.perf_counter() - started
    assert result.status_code == 200 and result.json()["total"] == 1000
    # Порог из design.md (1,5 с) с запасом для тестовой СУБД, точное измерение выполняется в smoke.
    assert elapsed < 1.5, elapsed


async def formula_chain(client):
    """Цена, объём и цепочка формул: цена за мл, затем «дороже среднего»."""
    route = ROOT + "/columns"
    for title in ["Цена", "Объём"]:
        await change(client, route, dict(SETTINGS, title=title, type="decimal"))
    for i in range(4):
        await change(client, ROOT + "/rows", {"name": f"Крем {i}"})
    state = await table(client)
    price, volume = (c["key"] for c in state["columns"][1:])
    data = [(100, 50), (300, 100), (None, 10), (90, 0)]
    for row, (p, v) in zip(state["rows"], data, strict=True):
        if p is not None:
            await change(client, row["endpoints"][price], {price: p})
        await change(client, row["endpoints"][volume], {volume: v})
    context = (await table(client))["formula_context"]
    await change(
        client, route, formula_settings('col("Цена") / col("Объём")', context, result="decimal", title="За мл")
    )
    context = (await table(client))["formula_context"]
    expression = 'col("За мл") > avg(col("За мл"))'
    await change(client, route, formula_settings(expression, context, result="boolean", title="Дороже"))
    return (await table(client)), route


async def test_formula_reads_other_formula_and_propagates_empty_and_error(client):
    state, _ = await formula_chain(client)
    per_ml, above = state["columns"][-2:]
    assert [c["title"] for c in state["columns"][-2:]] == ["За мл", "Дороже"]
    values = [(r["values"][per_ml["key"]], r["values"][above["key"]]) for r in state["rows"]]
    # Ошибка деления в одной строке даёт ошибку агрегата по «За мл», поэтому «Дороже» нигде не считается.
    assert values == [(2.0, None), (3.0, None), (None, None), (None, None)]
    issues = [r["formula_issues"] for r in state["rows"]]
    assert issues[0][above["key"]]["message"].startswith("Ошибка в строке «Крем 3»")
    assert issues[2][per_ml["key"]]["kind"] == "empty"
    assert issues[3][per_ml["key"]]["message"] == "Деление на ноль"
    assert above["filterable"] is False and above["sortable"] is True and per_ml["filterable"] is True
    condition = {"logic": None, "column": per_ml["uuid"], "operator": "gt", "value": 2.5}
    found = await client.post(
        ROOT + "/query", json={"filter": {"groups": [{"logic": None, "conditions": [condition]}]}}
    )
    assert [r["values"]["name"] for r in found.json()["rows"]] == ["Крем 1"]
    await change(client, ROOT + f"/rows/{state['rows'][3]['uuid']}")
    state = await table(client)
    values = [(r["values"][per_ml["key"]], r["values"][above["key"]]) for r in state["rows"]]
    assert values == [(2.0, False), (3.0, True), (None, None)]
    assert "«За мл» пуст" in state["rows"][2]["formula_issues"][above["key"]]["message"]
    price = state["columns"][1]["key"]
    await change(client, state["rows"][0]["endpoints"][price], {price: 1000})
    after = await table(client)
    assert after["rows"][0]["values"][per_ml["key"]] == 20.0 and after["rows"][0]["values"][above["key"]] is True


async def test_formula_cycle_chain_limit_and_delete_dependants(client):
    state, route = await formula_chain(client)
    per_ml, above = state["columns"][-2:]
    context = state["formula_context"]
    cycle = formula_settings('col("Дороже")', context, result="boolean", title="За мл", revision=1)
    cycle["type"] = "decimal"
    detail = error(
        await client.post(
            f"{route}/{per_ml['uuid']}",
            json=dict(cycle, formula=dict(expression='ifelse(col("Дороже"), 1, 2)', context=context, revision=1)),
        )
    )
    assert detail.startswith("Цикл формул: «За мл» → «Дороже» → «За мл»")
    preview_cycle = error(
        await formula_preview(
            client, context, 'ifelse(col("Дороже"), 1, 2)', type="decimal", column=per_ml["uuid"], revision=1
        )
    )
    assert preview_cycle.startswith("Цикл формул: «За мл» → «Дороже» → «За мл»")
    own = error(
        await client.post(
            f"{route}/{per_ml['uuid']}",
            json=dict(cycle, type="decimal", formula=dict(expression='col("За мл")', context=context, revision=1)),
        )
    )
    assert "Цикл формул: «За мл» → «За мл»" in own
    assert await table(client) == state
    assert "«Дороже»" in error(await client.delete(f"{route}/{per_ml['uuid']}"))
    price_error = error(await client.delete(f"{route}/{state['columns'][1]['uuid']}"))
    assert "«За мл»" in price_error and "«Дороже»" in price_error
    nested = error(await formula_preview(client, context, 'sum(col("Дороже"))', type="integer"))
    assert "Допустимо" in nested
    over = await formula_preview(client, context, 'avg(col("Дороже"))', type="decimal")
    assert over.status_code == 400
    preview = await formula_preview(client, context, 'col("За мл") * 2', type="decimal")
    data = preview.json()
    assert [d["title"] for d in data["dependencies"]] == ["За мл"]
    assert data["rows"][0]["value"] == 4.0
    assert any("«За мл»" in w and "1 строках" in w for w in data["warnings"])
    await change(client, f"{route}/{above['uuid']}")
    await change(client, f"{route}/{per_ml['uuid']}")


async def test_aggregate_over_formula_column_and_nested_aggregate(client):
    state, route = await formula_chain(client)
    context = state["formula_context"]
    result = await formula_preview(client, context, 'max(col("За мл"))', type="decimal")
    assert result.status_code == 200
    assert result.json()["aggregates"][0]["issue"]["message"].startswith("Ошибка в строке")
    await change(client, ROOT + f"/rows/{state['rows'][3]['uuid']}")
    state = await table(client)
    context = state["formula_context"]
    ok = await formula_preview(client, context, 'max(col("За мл"))', type="decimal")
    assert ok.json()["aggregates"] == [{"expression": 'max(col("За мл"))', "value": 3.0, "issue": None}]
    await change(client, route, formula_settings('max(col("За мл"))', context, result="decimal", title="Макс"))
    context = (await table(client))["formula_context"]
    detail = error(await formula_preview(client, context, 'sum(col("Макс"))', type="decimal"))
    assert "зависит от агрегата" in detail or "Агрегат" in detail


async def test_web_search_uses_whole_filtered_scope_and_keeps_regular_regex(client):
    await change(client, ROOT + "/columns", dict(SETTINGS, title="Объём"))
    await change(client, ROOT + "/columns", dict(SETTINGS, title="Описание", type="text"))
    names = ["КРЕМ ночной", "Шампунь", "Крем дневной", "Тоник", "Бальзам"]
    for name in names:
        await change(client, ROOT + "/rows", {"name": name})
    state = await table(client)
    volume, description = state["columns"][1:]
    for row, value in zip(state["rows"], [150, 200, 50, 50, 300], strict=True):
        await change(client, row["endpoints"][volume["key"]], {volume["key"]: value})
    await change(client, state["rows"][3]["endpoints"][description["key"]], {description["key"]: "Крем"})
    await change(
        client,
        ROOT + "/columns",
        formula_settings('sum(col("Объём"))', state["formula_context"], result="decimal", title="Сумма"),
    )
    totals = [{"column": volume["uuid"], "function": "sum"}]
    sort = [{"column": volume["uuid"], "direction": "desc"}]
    result = await run_query(client, {"search": "^крем", "totals": totals})
    assert [row["values"]["name"] for row in result["rows"]] == [names[0], names[2]]
    assert result["total"] == 2 and result["totals"][0]["value"] == 200

    groups = [
        {"logic": None, "conditions": [{"logic": None, "column": volume["uuid"], "operator": "gt", "value": 100}]},
        {"logic": "and", "conditions": [{"logic": None, "column": NAME_UUID, "operator": "regex", "value": "^Ш"}]},
        {"logic": "or", "conditions": [{"logic": None, "column": NAME_UUID, "operator": "regex", "value": "^КРЕМ"}]},
    ]
    never = [{"logic": None, "column": NAME_UUID, "operator": "equals", "value": "Несуществующее"}]
    groups += [{"logic": "or", "conditions": never} for _ in range(7)]
    for count in (9, 10):
        body = {"search": "^крем", "filter": {"groups": groups[:count]}, "sort": sort, "totals": totals}
        results = [
            await run_query(client, dict(body, pagination={"limit": 1, "offset": offset})) for offset in range(3)
        ]
        assert [result["rows"][0]["values"]["name"] for result in results] == [names[1], names[0], names[2]]
        for result in results:
            assert result["total"] == 3 and result["totals"][0]["value"] == 400
            assert result["rows"][0]["values"][result["columns"][-1]["key"]] == 400
    filtered = await run_query(client, dict(body, search=""))
    assert [row["values"]["name"] for row in filtered["rows"]] == [names[1], names[0]]
    assert filtered["total"] == 2 and filtered["totals"][0]["value"] == 350


async def test_web_search_pattern_limits(client):
    await change(client, ROOT + "/rows", {"name": "КРЕМ"})
    pattern = "^крем" + "()" * 125 + "$"
    assert len(pattern) == 256
    assert (await run_query(client, {"search": pattern}))["total"] == 1
    assert (await run_query(client, {"search": "^шампунь"}))["total"] == 0
    assert (await run_query(client, {"search": ""}))["total"] == 1
    assert "256" in error(await client.post(ROOT + "/query", json={"search": pattern + " "}))
    assert "регулярное выражение" in error(await client.post(ROOT + "/query", json={"search": "["}))
