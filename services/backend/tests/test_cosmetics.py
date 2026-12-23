from unittest.mock import AsyncMock
from uuid import UUID

import pytest
from httpx2 import ASGITransport, AsyncClient
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

import main
from models import cosmetic_values
from repositories.cosmetic_repository import CosmeticRepository

ROOT = "/api/cosmetics"
REGISTER = "/api/auth/register"
ACCOUNT = dict(email="care@example.com", password="test-password", first_name="Иван", last_name="Иванов")
STYLE = dict(hint="", align="left", bold=False, italic=False, underline=False)
SETTINGS = dict(title="Объём, мл", type="integer", editable=True, header=STYLE, cell=STYLE, fill=None)


@pytest.fixture
async def client(db):
    async with db.begin() as conn:
        await conn.exec_driver_sql("PRAGMA foreign_keys=ON")
    async with AsyncClient(transport=ASGITransport(app=main.app), base_url="https://panlab.example") as http:
        error(await http.get(ROOT), 401)
        error(await http.post(ROOT + "/rows", json={"name": "Мыло"}), 401)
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
    assert initial == {
        "rows": [],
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
                filterable=False,
                sortable=False,
            )
        ],
    }
    for name in [" ", "A" * 256, "\x00"]:
        error(await client.post(ROOT + "/rows", json={"name": name}))
    await change(client, ROOT + "/rows", {"name": "  Масло "})
    row = (await table(client))["rows"][0]
    path = ROOT + "/rows/" + row["uuid"]
    assert row == {"uuid": row["uuid"], "values": {"name": "Масло"}, "endpoints": {"name": path}}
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
