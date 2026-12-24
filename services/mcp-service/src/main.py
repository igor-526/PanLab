import logging

from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse

from api.guides import build_instructions
from api.http import TokenMiddleware
from api.tools import register_tools
from settings import SentrySettings, Settings
from utils.configure_sentry import configure_sentry


def build_mcp(debug: bool = False) -> MCPServer:
    server = MCPServer(name="PanLab", instructions=build_instructions(), debug=debug)
    register_tools(server)

    @server.custom_route("/health", methods=["GET"], include_in_schema=False)
    async def health(request: Request) -> JSONResponse:
        return JSONResponse({"status": "ok"})

    return server


def build_starlette(server: MCPServer) -> Starlette:
    # Stateless JSON-ответы. Host и Origin проверяет reverse-proxy, поэтому защита от DNS rebinding выключена.
    return server.streamable_http_app(
        stateless_http=True,
        json_response=True,
        host="0.0.0.0",
        transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
    )


logging.basicConfig(level=logging.INFO)
settings = Settings()
configure_sentry(SentrySettings(), settings.environment)
mcp = build_mcp(settings.debug)
starlette_app = build_starlette(mcp)
app = TokenMiddleware(starlette_app)
