from collections.abc import AsyncGenerator
from uuid import uuid4

import pytest
from httpx2 import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncEngine

import main

ROOT = "https://panlab.example/api/cosmetics"
INTEGRATION = "https://panlab.example/api/integrations/cosmetics"
NAME = "00000000-0000-0000-0000-000000000000"
ACCOUNT = dict(email="write@example.com", password="test-password", first_name="Иван", last_name="Иванов")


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


@pytest.fixture
async def headers(cookie: AsyncClient) -> dict[str, str]:
    return await register(cookie, ACCOUNT["email"])


async def create(api: AsyncClient, headers: dict[str, str], path: str, body: dict, status: int = 200) -> str:
    result = await api.post(INTEGRATION + path, json=body, headers=headers)
    assert result.status_code == status, result.text
    return result.json()["uuid"] if status == 200 else ""


async def send(api: AsyncClient, headers: dict[str, str], path: str, body: dict | None, status: int = 204) -> dict:
    result = await api.post(INTEGRATION + path, json=body, headers=headers)
    assert result.status_code == status, result.text
    return result.json() if status != 204 else {}


async def refuse(api: AsyncClient, headers: dict[str, str], path: str, body: dict | None, text: str = "") -> None:
    result = await api.post(INTEGRATION + path, json=body, headers=headers)
    assert result.status_code == 400 and isinstance(result.json()["detail"], str), result.text
    assert text in result.json()["detail"]


async def table(cookie: AsyncClient) -> dict:
    return (await cookie.get(ROOT)).json()


async def test_write_requires_token(api: AsyncClient, headers: dict[str, str]) -> None:
    row = str(uuid4())
    calls: tuple[tuple[str, str, dict | None], ...] = (
        ("post", "/rows", {"name": "x"}),
        ("post", f"/rows/{row}", {"name": "x"}),
        ("delete", f"/rows/{row}", None),
        ("post", f"/rows/{row}/cells/{row}", {"value": 1}),
        ("post", "/columns", {"title": "x", "type": "text"}),
        ("post", "/columns/order", {"uuids": []}),
        ("post", f"/columns/{row}", {}),
        ("delete", f"/columns/{row}", None),
        ("post", f"/columns/{row}/pin", {"pinned": True}),
        ("post", f"/columns/{row}/options", {"options": []}),
        ("post", "/columns/formula", {"title": "x", "type": "integer", "expression": "1"}),
        ("post", f"/columns/{row}/formula", {"expression": "1", "revision": 1}),
        ("post", "/formulas/validate", {"expression": "1", "type": "integer"}),
    )
    for method, path, body in calls:
        for bad in ({}, {"X-Integration-Token": "pl_wrong"}):
            result = await api.request(method, INTEGRATION + path, headers=bad, json=body)
            assert result.status_code == 401 and isinstance(result.json()["detail"], str), path


async def test_rows_and_cells_of_every_type(api: AsyncClient, cookie: AsyncClient, headers: dict[str, str]) -> None:
    kinds = {
        "text": ("Заметка", "привет"),
        "integer": ("Объём", 50),
        "decimal": ("Цена", 12.5),
        "boolean": ("Новое", True),
        "date": ("Годен до", "2027-02-15"),
        "time": ("Время", "09:30"),
        "datetime": ("Открыто", "2026-12-24T10:00:00Z"),
    }
    columns = {}
    for kind, (title, _) in kinds.items():
        columns[kind] = await create(api, headers, "/columns", {"title": title, "type": kind})
    columns["dictionary"] = await create(
        api,
        headers,
        "/columns",
        {"title": "Зона", "type": "dictionary", "multiple": True, "options": [{"label": "А"}, {"label": "Б"}]},
    )
    rows = [await create(api, headers, "/rows", {"name": f"Крем {i}"}) for i in range(10)]
    options = {o["label"]: o["uuid"] for o in (await table(cookie))["columns"][-1]["options"]}
    for kind, (_, value) in kinds.items():
        await send(api, headers, f"/rows/{rows[0]}/cells/{columns[kind]}", {"value": value})
    chosen = [options["Б"], options["А"]]
    await send(api, headers, f"/rows/{rows[0]}/cells/{columns['dictionary']}", {"value": chosen})
    await send(api, headers, f"/rows/{rows[1]}", {"name": "Гель"})
    state = await table(cookie)
    assert state["total"] == 10 and {r["values"]["name"] for r in state["rows"]} >= {"Гель", "Крем 0"}
    mine = (await api.get(f"{INTEGRATION}/rows/{rows[0]}", headers=headers)).json()
    for kind, (_, value) in kinds.items():
        assert mine["cells"][columns[kind]] == value
    assert [o["label"] for o in mine["cells"][columns["dictionary"]]] == ["А", "Б"]
    await send(api, headers, f"/rows/{rows[0]}/cells/{columns['integer']}", {"value": None})
    assert (await api.get(f"{INTEGRATION}/rows/{rows[0]}", headers=headers)).json()["cells"][
        columns["integer"]
    ] is None
    result = await api.delete(f"{INTEGRATION}/rows/{rows[2]}", headers=headers)
    assert result.status_code == 204 and (await table(cookie))["total"] == 9
    again = await api.delete(f"{INTEGRATION}/rows/{rows[2]}", headers=headers)
    assert again.status_code == 400


async def test_cell_errors(api: AsyncClient, cookie: AsyncClient, other: AsyncClient, headers: dict[str, str]) -> None:
    volume = await create(api, headers, "/columns", {"title": "Объём", "type": "integer"})
    locked = await create(api, headers, "/columns", {"title": "Служебная", "type": "text", "editable": False})
    single = await create(
        api,
        headers,
        "/columns",
        {"title": "Тип", "type": "dictionary", "multiple": False, "options": [{"label": "Крем"}]},
    )
    formula = await create(
        api, headers, "/columns/formula", {"title": "Двойной", "type": "integer", "expression": 'col("Объём") * 2'}
    )
    row = await create(api, headers, "/rows", {"name": "Гель"})
    path = f"/rows/{row}/cells/"
    await refuse(api, headers, path + formula, {"value": 1}, "Формульную")
    await refuse(api, headers, path + locked, {"value": "x"}, "запрещено")
    await refuse(api, headers, path + volume, {"value": "много"}, "не соответствует")
    await refuse(api, headers, path + volume, {"value": 1.5}, "не соответствует")
    await refuse(api, headers, path + str(uuid4()), {"value": 1}, "Колонка не найдена")
    await refuse(api, headers, f"/rows/{uuid4()}/cells/{volume}", {"value": 1}, "Средство не найдено")
    await refuse(api, headers, path + single, {"value": [str(uuid4())]}, "недоступен")
    await refuse(api, headers, path + single, {"value": ["not-uuid"]}, "UUID")
    await refuse(api, headers, path + volume, {"value": 1, "extra": 1})
    stranger = await register(other, "other@example.com")
    foreign = await create(other, stranger, "/rows", {"name": "Чужое"})
    await refuse(api, headers, f"/rows/{foreign}/cells/{volume}", {"value": 1}, "Средство не найдено")
    await refuse(other, stranger, f"/rows/{foreign}/cells/{volume}", {"value": 1}, "Колонка не найдена")
    await refuse(other, stranger, f"/rows/{row}", {"name": "взлом"}, "не найдено")
    state = await table(cookie)
    assert state["total"] == 1 and state["rows"][0]["values"]["name"] == "Гель"
    assert state["rows"][0]["values"]["obem"] is None
    assert (await table(other))["total"] == 1


async def test_columns_lifecycle(api: AsyncClient, cookie: AsyncClient, headers: dict[str, str]) -> None:
    first = await create(api, headers, "/columns", {"title": "Первая", "type": "text", "hint": "подсказка"})
    second = await create(api, headers, "/columns", {"title": "Вторая", "type": "integer", "fill": "#ffffff"})
    await send(
        api, headers, f"/columns/{first}", {"title": "Новая", "editable": False, "fill": "#aabbcc", "hint": "ещё"}
    )
    column = (await table(cookie))["columns"][1]
    assert column["title"] == "Новая" and column["editable"] is False and column["fill"] == "#aabbcc"
    assert column["header"]["hint"] == "ещё" and column["cell"]["hint"] == ""
    await send(api, headers, f"/columns/{first}", {"fill": None})
    await send(api, headers, f"/columns/{first}", {"title": None})
    column = (await table(cookie))["columns"][1]
    assert column["fill"] is None and column["title"] == "Новая"
    await send(api, headers, "/columns/order", {"uuids": [second, first]})
    await send(api, headers, f"/columns/{first}/pin", {"pinned": True})
    columns = (await table(cookie))["columns"]
    assert [c["uuid"] for c in columns[1:]] == [second, first] and columns[2]["pinned"] is True
    schema = (await api.get(INTEGRATION + "/schema", headers=headers)).json()["columns"]
    assert [c["uuid"] for c in schema[1:]] == [second, first]
    await refuse(api, headers, "/columns/order", {"uuids": [first]}, "по одному разу")
    await refuse(api, headers, f"/columns/{uuid4()}", {"title": "x"}, "Колонка не найдена")
    await refuse(api, headers, f"/columns/{uuid4()}/pin", {"pinned": True}, "Колонка не найдена")
    await refuse(api, headers, "/columns", {"title": "", "type": "text"})
    await refuse(api, headers, f"/columns/{first}/options", {"options": [{"label": "А"}]}, "справочником")
    assert (await api.delete(f"{INTEGRATION}/columns/{first}", headers=headers)).status_code == 204
    assert len((await table(cookie))["columns"]) == 2
    assert (await api.delete(f"{INTEGRATION}/columns/{first}", headers=headers)).status_code == 400


async def test_dictionary_options(api: AsyncClient, cookie: AsyncClient, headers: dict[str, str]) -> None:
    column = await create(
        api,
        headers,
        "/columns",
        {"title": "Зона", "type": "dictionary", "multiple": True, "options": [{"label": "А"}, {"label": "Б"}]},
    )
    row = await create(api, headers, "/rows", {"name": "Гель"})
    first, second = [o["uuid"] for o in (await table(cookie))["columns"][1]["options"]]
    await send(api, headers, f"/rows/{row}/cells/{column}", {"value": [first, second]})
    result = await send(
        api,
        headers,
        f"/columns/{column}/options",
        {"options": [{"uuid": second, "label": "Бэ"}, {"uuid": None, "label": "В"}]},
        200,
    )
    labels = [o["label"] for o in result["options"]]
    assert labels == ["Бэ", "В"] and result["options"][0]["uuid"] == second and result["options"][1]["uuid"]
    cell = (await api.get(f"{INTEGRATION}/rows/{row}", headers=headers)).json()["cells"][column]
    assert cell is None
    await send(api, headers, f"/rows/{row}/cells/{column}", {"value": [second]})
    await send(api, headers, f"/columns/{column}/options", {"options": [{"uuid": second, "label": "Бэ"}]}, 200)
    await refuse(
        api,
        headers,
        f"/columns/{column}/options",
        {"options": [{"uuid": str(uuid4()), "label": "Я"}]},
        "не принадлежит",
    )
    await send(api, headers, f"/columns/{column}", {"multiple": False})
    assert (await table(cookie))["columns"][1]["multiple"] is False


async def test_formulas(api: AsyncClient, cookie: AsyncClient, headers: dict[str, str]) -> None:
    volume = await create(api, headers, "/columns", {"title": "Объём", "type": "integer"})
    price = await create(api, headers, "/columns", {"title": "Цена", "type": "decimal"})
    rows = [await create(api, headers, "/rows", {"name": name}) for name in ("А", "Б", "В")]
    for row, (v, p) in zip(rows, ((50, 375), (0, 100), (None, 10)), strict=True):
        await send(api, headers, f"/rows/{row}/cells/{volume}", {"value": v})
        await send(api, headers, f"/rows/{row}/cells/{price}", {"value": p})
    before = await table(cookie)
    check = await send(api, headers, "/formulas/validate", {"expression": 'col("Цена") * 2', "type": "decimal"}, 200)
    assert check["valid"] is True and check["errors"] == [] and len(check["preview"]) == 3
    assert [r["value"] for r in check["preview"]] == [750.0, 200.0, 20.0]
    division = {"expression": 'col("Цена") / col("Объём")', "type": "decimal"}
    check = await send(api, headers, "/formulas/validate", division, 200)
    assert check["valid"] is False and any("Деление на ноль" in e and "«Б»" in e for e in check["errors"])
    assert len(check["preview"]) == 3
    for bad, text in (
        ({"expression": 'colx("Цена")', "type": "decimal"}, ""),
        ({"expression": 'col("Нет такой")', "type": "decimal"}, "не найдена"),
        ({"expression": 'col("Цена") + "a"', "type": "decimal"}, "несовместимые"),
        ({"expression": "1 +", "type": "integer"}, ""),
        ({"expression": 'col("Цена")', "type": "text"}, "несовместимое"),
        ({"expression": "1", "type": "dictionary"}, "справочника"),
        ({"expression": "1", "type": "integer", "column": price}, "нет формулы"),
    ):
        check = await send(api, headers, "/formulas/validate", bad, 200)
        assert check["valid"] is False and check["preview"] == [] and text in check["errors"][0], bad
    await refuse(
        api,
        headers,
        "/formulas/validate",
        {"expression": "1", "type": "integer", "column": str(uuid4())},
        "не найдена",
    )
    assert await table(cookie) == before
    refused = {"title": "Плохая", "type": "decimal", "expression": 'col("Нет")'}
    await refuse(api, headers, "/columns/formula", refused, "не найдена")
    assert len((await table(cookie))["columns"]) == 3
    double = await create(
        api,
        headers,
        "/columns/formula",
        {"title": "Двойная", "type": "decimal", "expression": 'col("Цена") * 2', "hint": "x2"},
    )
    column = (await table(cookie))["columns"][3]
    assert column["uuid"] == double and column["editable"] is False and column["formula"]["revision"] == 1
    assert column["header"]["hint"] == "x2"
    await refuse(
        api, headers, f"/columns/{double}/formula", {"expression": 'col("Цена") * 3', "revision": 5}, "уже изменилась"
    )
    await send(api, headers, f"/columns/{double}/formula", {"expression": 'col("Цена") * 3', "revision": 1})
    state = await table(cookie)
    assert state["columns"][3]["formula"]["revision"] == 2
    assert [r["values"]["dvoynaya"] for r in state["rows"]] == [1125.0, 300.0, 30.0]
    check = await send(
        api, headers, "/formulas/validate", {"expression": 'col("Цена") * 4', "type": "decimal", "column": double}, 200
    )
    assert check["valid"] is True
    await refuse(api, headers, f"/columns/{price}/formula", {"expression": "1", "revision": 1}, "нет формулы")
    await refuse(api, headers, f"/columns/{uuid4()}/formula", {"expression": "1", "revision": 1}, "не найдена")
    await refuse(api, headers, f"/columns/{double}/formula", {"expression": 'col("Нет")', "revision": 2}, "не найдена")
    await refuse(api, headers, f"/columns/{double}/options", {"options": []}, "справочником")
    deleted = await api.delete(f"{INTEGRATION}/columns/{price}", headers=headers)
    assert deleted.status_code == 400 and "«Двойная»" in deleted.json()["detail"]
    assert len((await table(cookie))["columns"]) == 4
    await send(api, headers, f"/columns/{double}", {"title": "Тройная", "hint": "h"})
    assert (await table(cookie))["columns"][3]["title"] == "Тройная"
    await send(api, headers, f"/rows/{rows[1]}/cells/{volume}", {"value": 5})
    assert (await api.delete(f"{INTEGRATION}/columns/{double}", headers=headers)).status_code == 204
    assert (await api.delete(f"{INTEGRATION}/columns/{price}", headers=headers)).status_code == 204


def test_openapi_write() -> None:
    schema = main.app.openapi()
    for path, methods in schema["paths"].items():
        if path.startswith("/api/integrations/cosmetics"):
            for operation in methods.values():
                expected = {"200", "204", "400", "401"}
                if path.endswith(("/query", "/presets/{preset_id}")):
                    expected.add("404")
                assert set(operation["responses"]) <= expected
