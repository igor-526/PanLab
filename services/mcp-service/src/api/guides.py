from mcp.server.mcpserver import MCPServer
from mcp_types import ToolAnnotations

from core.entities import GUIDES, GuideTopic
from depends.services import get_guide_service

from .errors import tool_errors

UUID_RULE = (
    "UUIDs are internal ids for tool calls. Never show them to the user: refer to columns, rows and options "
    "by title or name. Show a UUID only if the user explicitly asks for it."
)

GUIDES_HINT = "Call get_guide() with no topic to list the guides, get_guide(topic) to read one."


def build_instructions() -> str:
    """Основная инструкция: правила, порядок работы и темы руководств из реестра."""
    topics = "\n".join(f"- {topic.value}: open {entry.when}." for topic, entry in GUIDES.items())
    return f"""PanLab cosmetics workspace tools.

Rules:
- {UUID_RULE}
- Never delete rows or columns unless the user explicitly asks. Ask in chat when the request is ambiguous.
- Do not guess formats. Read the matching guide first.

Workflow:
1. Call get_table_schema first to learn the columns, types and dictionary options.
2. Read a guide before the task it covers. {GUIDES_HINT}
3. For several rows, columns or options use apply_batch (read the batch guide), not one call per item.
4. Verify the result with list_cosmetics, get_cosmetic or get_cosmetics.

Guides:
{topics}"""


def register_guide_tools(server: MCPServer) -> None:
    @server.tool(
        name="get_guide",
        description=(
            "Return a PanLab guide. Without topic it returns the table of contents: every topic and when to open it. "
            "Read the matching guide BEFORE a task it covers. " + GUIDES_HINT
        ),
        annotations=ToolAnnotations(title="Get guide", read_only_hint=True),
    )
    @tool_errors
    async def get_guide(topic: GuideTopic | None = None) -> str:
        return get_guide_service().get(topic)

    @server.resource(
        "panlab://guides",
        name="guides",
        description="Table of contents of PanLab guides, same text as get_guide without a topic.",
        mime_type="text/markdown",
    )
    @tool_errors
    async def guides_resource() -> str:
        return get_guide_service().index()

    @server.resource(
        "panlab://guides/{topic}",
        name="guide",
        description="PanLab guide by topic, same text as get_guide(topic).",
        mime_type="text/markdown",
    )
    @tool_errors
    async def guide_resource(topic: str) -> str:
        return get_guide_service().get(topic)
