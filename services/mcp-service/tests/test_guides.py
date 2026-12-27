import pytest

from api.guides import UUID_RULE, build_instructions
from core.entities import GUIDES, GuideEntry, GuideTopic
from core.exceptions import ClientError
from core.services import GuideService
from depends import utils

from .test_service import call as post
from .test_service import rpc, running
from .test_write_tools import GUIDE, GUIDES_DIR, PATH, tool


class Extra:
    value = "extra"


class FakeGuides:
    def text(self, topic: GuideTopic) -> str:
        return f"text of {topic.value}"


def test_index_and_get() -> None:
    service = GuideService(FakeGuides())
    index = service.index()
    assert all(topic.value in index and entry.when in index for topic, entry in GUIDES.items())
    assert service.get(None) == index
    assert service.get("formulas") == "text of formulas"
    with pytest.raises(ClientError, match="formulas"):
        service.get("nope")


def test_new_topic_reaches_instructions_and_index(monkeypatch) -> None:
    topics = dict(GUIDES)
    extra = Extra()
    topics[extra] = GuideEntry(title="Extra", when="when extra is needed", file="extra.md")  # type: ignore[index]
    monkeypatch.setattr("api.guides.GUIDES", topics)
    monkeypatch.setattr("core.services.guide_service.GUIDES", topics)
    assert "when extra is needed" in build_instructions()
    assert "when extra is needed" in GuideService(FakeGuides()).index()


def test_instructions_content() -> None:
    text = build_instructions()
    assert len(text.splitlines()) <= 25
    assert UUID_RULE in text and "get_table_schema" in text and "get_guide" in text
    assert all(topic.value in text for topic in GUIDES)
    assert "clarify duplicate names" in text
    assert "workspace_uuid in every table call" in text
    assert "Get confirmation after describing the impact" in text
    assert "column_uuids" in text and "pass [] for empty cells" in text


async def initialize_instructions(http) -> str:
    body = {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}
    reply = await post(http, PATH, rpc("initialize", body))
    return reply.json()["result"]["instructions"]


async def test_protocol_surface(monkeypatch) -> None:
    monkeypatch.setenv("GUIDES_DIR", str(GUIDES_DIR))
    utils.get_settings.cache_clear()
    async with running(monkeypatch) as http:
        try:
            assert await initialize_instructions(http) == build_instructions()
            listed = (await post(http, PATH, rpc("tools/list"))).json()["result"]["tools"]
            by_name = {tool_["name"]: tool_ for tool_ in listed}
            schema = by_name["get_guide"]["inputSchema"]
            assert "formulas" in str(schema) and "topic" in schema["properties"]
            assert UUID_RULE in by_name["get_table_schema"]["description"]
            assert "Deprecated" in by_name["get_formula_guide"]["description"]
            index = (await tool(http, "get_guide", {}))["content"][0]["text"]
            assert "formulas" in index
            text = GUIDE.read_text(encoding="utf-8")
            assert (await tool(http, "get_guide", {"topic": "formulas"}))["content"][0]["text"] == text
            assert (await tool(http, "get_formula_guide", {}))["content"][0]["text"] == text
            workspaces = (GUIDES_DIR / "workspaces.md").read_text(encoding="utf-8")
            assert (await tool(http, "get_guide", {"topic": "workspaces"}))["content"][0]["text"] == workspaces
            for uri, expected in (
                ("panlab://guides/formulas", text),
                ("panlab://guides/workspaces", workspaces),
                ("panlab://guides", index),
            ):
                resource = await post(http, PATH, rpc("resources/read", {"uri": uri}))
                assert resource.json()["result"]["contents"][0]["text"] == expected
            bad = await tool(http, "get_guide", {"topic": "nope"})
            assert bad["isError"] is True
            prompt = await post(http, PATH, rpc("prompts/get", {"name": "cleanup_columns", "arguments": {}}))
            assert UUID_RULE in prompt.json()["result"]["messages"][0]["content"]["text"]
        finally:
            utils.get_settings.cache_clear()
