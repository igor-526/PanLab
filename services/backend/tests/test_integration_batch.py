import asyncio
from collections.abc import AsyncGenerator
from uuid import UUID, uuid4

import pytest
from httpx2 import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncEngine

import main
from core.schemas.api import BatchOperation, BatchOperationResult
from core.services import CosmeticBatchService

ROOT = "https://panlab.example/api/cosmetics"
INTEGRATION = "https://panlab.example/api/integrations/cosmetics"
ACCOUNT = dict(email="batch@example.com", password="test-password", first_name="Иван", last_name="Иванов")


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


async def batch(
    api: AsyncClient,
    headers: dict[str, str],
    ops: list[dict],
    dry: bool = False,
    destructive: bool = False,
    status: int = 200,
) -> dict:
    path = "/batch/destructive" if destructive else "/batch"
    result = await api.post(INTEGRATION + path, json={"operations": ops, "dry_run": dry}, headers=headers)
    assert result.status_code == status, result.text
    return result.json()


async def total(cookie: AsyncClient) -> int:
    return (await cookie.get(ROOT)).json()["total"]


SCHEMA = [
    {
        "op": "create_columns",
        "columns": [
            {"title": "Объём", "type": "integer", "as": "vol"},
            {
                "title": "Зона",
                "type": "dictionary",
                "multiple": False,
                "options": [{"label": "А"}, {"label": "Б"}],
                "as": "zone",
            },
            {"title": "Двойной", "type": "integer", "expression": 'col("Объём") * 2', "as": "twice"},
        ],
    }
]


async def test_schema_and_rows_in_two_calls(api: AsyncClient, cookie: AsyncClient, headers: dict[str, str]) -> None:
    done = await batch(api, headers, SCHEMA)
    vol, zone, twice = done["results"][0]["created"]
    labels = {o["label"]: o["uuid"] for o in done["results"][0]["options"][0]["options"]}
    rows = [{"name": f"Крем {i}", "cells": {vol: i, zone: [labels["А"]]}} for i in range(200)]
    filled = await batch(api, headers, [{"op": "create_rows", "rows": rows}])
    assert len(filled["results"][0]["created"]) == 200 and await total(cookie) == 200
    one = (await api.get(f"{INTEGRATION}/rows/{filled['results'][0]['created'][5]}", headers=headers)).json()
    assert one["cells"][vol] == 5 and one["cells"][twice] == 10
    got = await api.post(
        INTEGRATION + "/rows/get", json={"rows": filled["results"][0]["created"][:3][::-1]}, headers=headers
    )
    assert [r["name"] for r in got.json()["rows"]] == ["Крем 2", "Крем 1", "Крем 0"]


async def test_aliases_in_same_batch(api: AsyncClient, headers: dict[str, str]) -> None:
    done = await batch(
        api,
        headers,
        SCHEMA
        + [
            {"op": "create_rows", "rows": [{"name": "Гель", "as": "gel", "cells": {"@vol": 7, "@zone": ["@zone.Б"]}}]},
            {"op": "set_cells", "cells": [{"row": "@gel", "column": "@vol", "value": 9}]},
        ],
    )
    vol, zone, _ = done["results"][0]["created"]
    row = done["results"][1]["created"][0]
    cells = (await api.get(f"{INTEGRATION}/rows/{row}", headers=headers)).json()["cells"]
    assert cells[vol] == 9 and cells[zone]["label"] == "Б"


async def test_error_index_and_rollback(api: AsyncClient, cookie: AsyncClient, headers: dict[str, str]) -> None:
    ops = SCHEMA + [{"op": "create_rows", "rows": [{"name": "Крем", "cells": {"@vol": "текст"}}]}]
    result = await api.post(INTEGRATION + "/batch", json={"operations": ops}, headers=headers)
    assert result.status_code == 400 and "Операция #1 (create_rows)" in result.json()["detail"]
    assert len((await cookie.get(ROOT)).json()["columns"]) == 1 and await total(cookie) == 0
    unknown = await api.post(
        INTEGRATION + "/batch",
        json={"operations": [{"op": "set_cells", "cells": [{"row": "@x", "column": "@y", "value": 1}]}]},
        headers=headers,
    )
    assert (
        unknown.status_code == 400 and "Операция #0" in unknown.json()["detail"] and "@x" in unknown.json()["detail"]
    )


async def test_dry_run_changes_nothing(api: AsyncClient, cookie: AsyncClient, headers: dict[str, str]) -> None:
    done = await batch(api, headers, SCHEMA + [{"op": "create_rows", "rows": [{"name": "Крем"}]}], dry=True)
    assert done["dry_run"] is True and len(done["results"][1]["created"]) == 1
    assert len((await cookie.get(ROOT)).json()["columns"]) == 1 and await total(cookie) == 0


async def test_limits_and_validation(api: AsyncClient, headers: dict[str, str]) -> None:
    rows = [{"name": "x"}] * 251
    assert (
        await api.post(
            INTEGRATION + "/batch", json={"operations": [{"op": "create_rows", "rows": rows}]}, headers=headers
        )
    ).status_code == 400
    two = [{"op": "create_rows", "rows": [{"name": "x"}] * 200}] * 2
    result = await api.post(INTEGRATION + "/batch", json={"operations": two}, headers=headers)
    assert result.status_code == 400 and "лимит 250" in result.json()["detail"]
    many = [{"op": "pin_columns", "columns": [{"column": str(uuid4()), "pinned": True}]}] * 51
    assert (await api.post(INTEGRATION + "/batch", json={"operations": many}, headers=headers)).status_code == 400
    bad = await api.post(
        INTEGRATION + "/batch", json={"operations": [{"op": "delete_rows", "rows": [str(uuid4())]}]}, headers=headers
    )
    assert (
        bad.status_code == 400
        and "Операция #0" in bad.json()["detail"]
        and "/batch/destructive" not in bad.json()["detail"]
    )
    typo = await api.post(
        INTEGRATION + "/batch", json={"operations": [{"op": "create_rows", "rows": [{"nme": "x"}]}]}, headers=headers
    )
    assert typo.status_code == 400 and "Операция #0" in typo.json()["detail"]
    alias = [
        {
            "op": "create_columns",
            "columns": [{"title": "А", "type": "text", "as": "a"}, {"title": "Б", "type": "text", "as": "a"}],
        }
    ]
    assert (
        "уже занят"
        in (await api.post(INTEGRATION + "/batch", json={"operations": alias}, headers=headers)).json()["detail"]
    )


async def test_filter_operations_with_preview(api: AsyncClient, cookie: AsyncClient, headers: dict[str, str]) -> None:
    done = await batch(
        api, headers, SCHEMA[:1] and [{"op": "create_columns", "columns": [{"title": "Объём", "type": "integer"}]}]
    )
    vol = done["results"][0]["created"][0]
    await batch(
        api, headers, [{"op": "create_rows", "rows": [{"name": f"Р{i}", "cells": {vol: i}} for i in range(10)]}]
    )
    where = {"groups": [{"conditions": [{"column": vol, "operator": "gte", "value": 5}]}]}
    low = {"groups": [{"conditions": [{"column": vol, "operator": "lt", "value": 5}]}]}
    preview = await batch(
        api, headers, [{"op": "set_cells_where", "filter": where, "column": vol, "value": 100}], dry=True
    )
    assert preview["results"][0]["affected"] == 5 and len(preview["results"][0]["samples"]) == 5
    op = {"op": "set_cells_where", "filter": where, "column": vol, "value": 100}
    missing = await api.post(INTEGRATION + "/batch", json={"operations": [op]}, headers=headers)
    assert missing.status_code == 400 and "expected_affected" in missing.json()["detail"]
    wrong = await api.post(
        INTEGRATION + "/batch", json={"operations": [{**op, "expected_affected": 4}]}, headers=headers
    )
    assert wrong.status_code == 400 and "ожидалось 4" in wrong.json()["detail"]
    await batch(api, headers, [{**op, "expected_affected": 5}])
    clear = {"op": "clear_cells_where", "filter": where, "column": vol, "expected_affected": 5}
    await batch(api, headers, [clear], destructive=True)
    drop = {"op": "delete_rows_where", "filter": low, "expected_affected": 5}
    pre = await batch(api, headers, [drop], dry=True, destructive=True)
    assert pre["results"][0]["affected"] == 5 and await total(cookie) == 10
    await batch(api, headers, [drop], destructive=True)
    assert await total(cookie) == 5
    empty = await api.post(
        INTEGRATION + "/batch/destructive",
        json={"operations": [{"op": "delete_rows_where", "filter": {"groups": []}, "expected_affected": 0}]},
        headers=headers,
    )
    assert empty.status_code == 400


async def test_destructive_rows_and_columns(api: AsyncClient, cookie: AsyncClient, headers: dict[str, str]) -> None:
    done = await batch(api, headers, SCHEMA)
    vol, _, twice = done["results"][0]["created"]
    rows = (await batch(api, headers, [{"op": "create_rows", "rows": [{"name": "а"}, {"name": "б"}]}]))["results"][0][
        "created"
    ]
    needs = await api.post(
        INTEGRATION + "/batch/destructive", json={"operations": [{"op": "delete_rows", "rows": rows}]}, headers=headers
    )
    assert needs.status_code == 400 and await total(cookie) == 2
    pre = await batch(api, headers, [{"op": "delete_rows", "rows": rows}], dry=True, destructive=True)
    assert pre["results"][0]["affected"] == 2 and pre["results"][0]["samples"][0]["name"] in {"а", "б"}
    await batch(api, headers, [{"op": "delete_rows", "rows": rows, "expected_affected": 2}], destructive=True)
    assert await total(cookie) == 0
    blocked = await api.post(
        INTEGRATION + "/batch/destructive",
        json={"operations": [{"op": "delete_columns", "columns": [vol]}]},
        headers=headers,
    )
    assert blocked.status_code == 400 and "формулах" in blocked.json()["detail"]
    await batch(api, headers, [{"op": "delete_columns", "columns": [twice, vol]}], destructive=True)
    assert len((await cookie.get(ROOT)).json()["columns"]) == 2


async def test_column_and_formula_operations(api: AsyncClient, cookie: AsyncClient, headers: dict[str, str]) -> None:
    done = await batch(api, headers, SCHEMA)
    vol, zone, twice = done["results"][0]["created"]
    options = await batch(
        api, headers, [{"op": "set_options", "columns": [{"column": zone, "options": [{"label": "В"}]}]}]
    )
    assert [o["label"] for o in options["results"][0]["options"][0]["options"]] == ["В"]
    await batch(
        api,
        headers,
        [
            {"op": "update_columns", "columns": [{"column": vol, "title": "Литры"}]},
            {"op": "pin_columns", "columns": [{"column": vol, "pinned": True}]},
            {"op": "update_formulas", "formulas": [{"column": twice, "expression": 'col("Литры") * 3'}]},
            {"op": "reorder_columns", "columns": [twice, zone, vol]},
        ],
    )
    columns = (await cookie.get(ROOT)).json()["columns"]
    assert [c["title"] for c in columns] == ["Наименование", "Двойной", "Зона", "Литры"]
    assert columns[1]["formula"]["revision"] == 2
    rename = await batch(
        api,
        headers,
        [
            {"op": "create_rows", "rows": [{"name": "Старое", "as": "r"}]},
            {"op": "rename_rows", "rows": [{"row": "@r", "name": "Новое"}]},
        ],
    )
    got = await api.get(f"{INTEGRATION}/rows/{rename['results'][0]['created'][0]}", headers=headers)
    assert got.json()["name"] == "Новое"


async def test_isolation_and_auth(
    api: AsyncClient, other: AsyncClient, cookie: AsyncClient, headers: dict[str, str]
) -> None:
    for path in ("/batch", "/batch/destructive", "/rows/get"):
        assert (
            await api.post(INTEGRATION + path, json={}, headers={"X-Integration-Token": "pl_wrong"})
        ).status_code == 401
    done = await batch(api, headers, [{"op": "create_rows", "rows": [{"name": "Мой"}]}])
    row = done["results"][0]["created"][0]
    stranger = await register(other, "batch-other@example.com")
    result = await api.post(INTEGRATION + "/rows/get", json={"rows": [row]}, headers=stranger)
    assert result.status_code == 400 and "Строка #0" in result.json()["detail"]
    cross = await api.post(
        INTEGRATION + "/batch/destructive",
        json={"operations": [{"op": "delete_rows", "rows": [row], "expected_affected": 1}]},
        headers=stranger,
    )
    assert cross.status_code == 400 and await total(cookie) == 1


async def test_timeout_rolls_back(
    api: AsyncClient, cookie: AsyncClient, headers: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    original = CosmeticBatchService._apply

    async def slow(
        self: CosmeticBatchService,
        workspace: UUID,
        index: int,
        operation: BatchOperation,
        aliases: dict[str, UUID],
        dry_run: bool,
    ) -> BatchOperationResult:
        result = await original(self, workspace, index, operation, aliases, dry_run)
        await asyncio.sleep(0.2)
        return result

    monkeypatch.setattr(CosmeticBatchService, "_apply", slow)
    monkeypatch.setattr(main.app.state.settings, "batch_timeout_seconds", 0.05)
    result = await api.post(
        INTEGRATION + "/batch", json={"operations": [{"op": "create_rows", "rows": [{"name": "x"}]}]}, headers=headers
    )
    assert result.status_code == 400 and "лимит времени" in result.json()["detail"]
    assert await total(cookie) == 0


async def test_formula_chain_in_one_batch_by_alias(
    api: AsyncClient, cookie: AsyncClient, headers: dict[str, str]
) -> None:
    ops = [
        {"op": "create_columns", "columns": [{"title": "Объём", "type": "integer", "as": "vol"}]},
        {
            "op": "create_columns",
            "columns": [
                {"title": "Двойной", "type": "integer", "expression": 'col_id("@vol") * 2', "as": "twice"},
            ],
        },
        {
            "op": "create_columns",
            "columns": [{"title": "Тройной", "type": "integer", "expression": 'col_id("@twice") + col_id("@vol")'}],
        },
        {"op": "create_rows", "rows": [{"name": "Гель", "cells": {"@vol": 5}}]},
    ]
    done = await batch(api, headers, ops)
    vol, twice, triple = (done["results"][i]["created"][0] for i in range(3))
    row = (await api.get(f"{INTEGRATION}/rows/{done['results'][3]['created'][0]}", headers=headers)).json()
    assert row["cells"][twice] == 10 and row["cells"][triple] == 15
    before = await total(cookie)
    bad = ops[:1] + [
        {"op": "create_columns", "columns": [{"title": "Х", "type": "integer", "expression": 'col_id("@nope")'}]}
    ]
    failed = await api.post(INTEGRATION + "/batch", json={"operations": bad}, headers=headers)
    assert (
        failed.status_code == 400 and "Псевдоним @nope" in failed.json()["detail"] and "#1" in failed.json()["detail"]
    )
    assert await total(cookie) == before
    result = (
        await api.post(
            INTEGRATION + "/formulas/validate",
            json={"expression": 'col("Тройной") + 1', "type": "integer"},
            headers=headers,
        )
    ).json()
    assert result["valid"] is True
    assert [(d["title"], d["formula"]) for d in result["dependencies"]] == [("Тройной", True), ("Двойной", True)] or [
        d["title"] for d in result["dependencies"]
    ][0] == "Тройной"
