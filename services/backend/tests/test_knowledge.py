from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from httpx2 import ASGITransport, AsyncClient
from sqlalchemy import event
from sqlalchemy.exc import IntegrityError

import main
from repositories.article_repository import ArticleRepository

REG = dict(email="tree@example.com", password="test-password", first_name="Иван", last_name="Иванов")
REGISTER = "https://panlab.example/api/auth/register"


@pytest.fixture
async def client(db):
    async with AsyncClient(
        transport=ASGITransport(app=main.app), base_url="https://panlab.example/api/knowledge/"
    ) as http:
        assert (await http.post(REGISTER, json=REG)).status_code == 200
        yield http


def error(response, code=400):
    assert response.status_code == code
    assert set(response.json()) == {"detail"}
    assert isinstance(response.json()["detail"], str)


async def create(client, resource, name, parent=None):
    response = await client.post(resource, json={"name": name, "parent_uuid": parent})
    assert response.status_code == 200
    data = response.json()
    assert data == dict(name=name.strip(), parent_uuid=parent, uuid=data["uuid"])
    return data["uuid"]


async def change(client, path, **params):
    response = await client.post(path, json=params)
    assert response.status_code == 204 and not response.content


async def test_read_write_and_tree(client, db):
    parent = await create(client, "folders", "  Документы ")
    child = await create(client, "folders", "Личные", parent)
    first = await create(client, "articles", "Первая", child)
    second = await create(client, "articles", "Вторая")
    path = f"articles/{first}"
    assert (await client.get(path)).json()["markdown"] == ""
    text = "# Текст\n\n- [ссылка](https://example.com)\n"
    await change(client, path, markdown=text)
    await change(client, path + "/rename", name="  А  ")
    await change(client, f"folders/{child}/rename", name="Архив")
    data = dict(uuid=first, name="А", parent_uuid=child)
    assert (await client.get(path)).json() == dict(**data, markdown=text)
    queries = []
    event.listen(db.sync_engine, "before_cursor_execute", lambda conn, cursor, sql, *args: queries.append(sql))
    assert (await client.get("articles")).json() == [data, dict(uuid=second, name="Вторая", parent_uuid=None)]
    assert not any("markdown" in sql for sql in queries)
    assert dict(uuid=child, name="Архив", parent_uuid=parent) in (await client.get("folders")).json()
    await change(client, path, markdown="")
    assert (await client.get(path)).json()["markdown"] == ""


@pytest.mark.parametrize("resource", ["folders", "articles"])
async def test_batches(client, resource):
    target = await create(client, "folders", "Цель")
    ids = [await create(client, resource, title) for title in ("Первый", "Второй")]
    for folder in (target, None):
        await change(client, resource + "/move", uuids=ids, target_folder_uuid=folder)
        items = (await client.get(resource)).json()
        assert {item["uuid"] for item in items if item["parent_uuid"] == folder and item["uuid"] != target} == set(ids)
    await change(client, resource + "/delete", uuids=ids)
    assert not any(item["uuid"] in ids for item in (await client.get(resource)).json())


@pytest.mark.parametrize("resource", ["folders", "articles"])
async def test_isolation_and_missing_members(client, resource):
    foreign = await create(client, resource, "Чужой")
    folder = await create(client, "folders", "Чужая папка")
    assert (await client.post(REGISTER, json={**REG, "email": "two@example.com"})).status_code == 200
    assert (await client.get(resource)).json() == []
    own = await create(client, resource, "Свой")
    destination = await create(client, "folders", "Цель")
    before = (await client.get(resource)).json()
    if resource == "articles":
        error(await client.get(f"articles/{foreign}"))
        error(await client.post(f"articles/{foreign}", json={"markdown": "Текст"}))
    error(await client.post(f"{resource}/{foreign}/rename", json={"name": "Тест"}))
    error(await client.post(resource, json={"name": "Тест", "parent_uuid": folder}))
    error(await client.post(resource + "/move", json={"uuids": [own], "target_folder_uuid": folder}))
    error(await client.post(resource + "/move", json={"uuids": [own]}))
    for ids in ([], [own, foreign], [own, str(uuid4())]):
        error(await client.post(resource + "/move", json={"uuids": ids, "target_folder_uuid": destination}))
        assert (await client.get(resource)).json() == before
        error(await client.post(resource + "/delete", json={"uuids": ids}))
        assert (await client.get(resource)).json() == before
    for name in ("  ", "x" * 256, "a\0b"):
        error(await client.post(resource, json={"name": name, "parent_uuid": None}))
    client.cookies.clear()
    error(await client.get(resource), 401)
    error(await client.post(resource + "/delete", json={"uuids": [own]}), 401)


async def test_subtrees(client):
    root = await create(client, "folders", "Корень")
    branch = await create(client, "folders", "Ветка", root)
    leaf = await create(client, "folders", "Лист", branch)
    empty = await create(client, "folders", "Свободная")
    article = await create(client, "articles", "Файл", leaf)
    before = (await client.get("folders")).json()
    for ids, target in (([root], root), ([root], leaf), ([root, leaf], None), ([empty, branch], leaf)):
        error(await client.post("folders/move", json={"uuids": ids, "target_folder_uuid": target}))
    for full in [leaf, branch]:
        error(await client.post("folders/delete", json={"uuids": [empty, full]}))
    assert (await client.get("folders")).json() == before
    await change(client, "folders/move", uuids=[root], target_folder_uuid=empty)
    assert {x["uuid"]: x["parent_uuid"] for x in (await client.get("folders")).json()} == {
        empty: None,
        root: empty,
        branch: root,
        leaf: branch,
    }
    assert (await client.get(f"articles/{article}")).json()["parent_uuid"] == leaf


async def test_markdown_limit_and_unexpected_error(client, monkeypatch, caplog):
    path = "articles/" + await create(client, "articles", "Большая")
    text = "я" * 1_000_000
    await change(client, path, markdown=text)
    error(await client.post(path, json={"markdown": text + "!"}))
    assert (await client.get(path)).json()["markdown"] == text
    failure = IntegrityError("private", {}, RuntimeError("private"))
    monkeypatch.setattr(ArticleRepository, "save", AsyncMock(side_effect=failure))
    response = await client.post(path, json={"markdown": "private"})
    error(response)
    assert "IntegrityError" in caplog.text and "private" not in response.text + caplog.text
    assert "внутренняя ошибка" in response.json()["detail"]
