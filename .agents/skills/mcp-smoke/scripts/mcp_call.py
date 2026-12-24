"""Консольный клиент MCP для smoke. Запуск: uv run --project services/mcp-service python <этот файл> ..."""

import argparse
import asyncio
import json
import sys
from pathlib import Path

import httpx2
from mcp.client.session import ClientSession
from mcp.client.streamable_http import streamable_http_client

DEFAULT_CONFIG = Path(__file__).resolve().parent.parent / "mcp.json"


def resolve(args: argparse.Namespace) -> tuple[str, dict[str, str]]:
    """Адрес и заголовки. Токен берётся из флагов либо из mcp.json."""
    if args.url:
        url = args.url
    else:
        url = json.loads(Path(args.config).read_text())["mcpServers"][args.server]["url"]
    headers: dict[str, str] = {}
    if args.bearer:
        base = url.split("/t/")[0].removesuffix("/mcp")
        url = f"{base}/mcp"
        headers["Authorization"] = f"Bearer {args.bearer}"
    return url, headers


async def run(args: argparse.Namespace) -> int:
    url, headers = resolve(args)
    async with httpx2.AsyncClient(headers=headers, timeout=20) as http:
        async with streamable_http_client(url, http_client=http) as streams:
            async with ClientSession(*streams[:2]) as session:
                await session.initialize()
                if args.command == "list":
                    listed = await session.list_tools()
                    for tool in listed.tools:
                        read_only = getattr(tool.annotations, "read_only_hint", None)
                        print(f"{tool.name}\treadOnly={read_only}\t{tool.description}")
                    return 0
                result = await session.call_tool(args.tool, json.loads(args.arguments))
                text = " ".join(getattr(block, "text", "") for block in result.content)
                print(text)
                return 1 if result.is_error else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(DEFAULT_CONFIG))
    parser.add_argument("--server", default="panlab")
    parser.add_argument("--url", help="Полный адрес MCP, переопределяет конфиг")
    parser.add_argument("--bearer", help="Токен для заголовка Authorization: Bearer на /mcp")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    call = sub.add_parser("call")
    call.add_argument("tool")
    call.add_argument("arguments", nargs="?", default="{}")
    args = parser.parse_args()
    try:
        return asyncio.run(run(args))
    except Exception as exc:  # noqa: BLE001
        print(f"Ошибка MCP-клиента: {type(exc).__name__}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

