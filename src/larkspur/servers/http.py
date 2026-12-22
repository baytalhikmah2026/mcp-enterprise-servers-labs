"""The data room at a network address: the same server as larkspur-dataroom, for many clients at once.

It speaks MCP over Streamable HTTP: every message is a POST to one address, /mcp.
Run:  uv run larkspur-dataroom-http
"""
import uvicorn
from mcp.server.transport_security import TransportSecuritySettings
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from starlette.applications import Starlette
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import Response

from larkspur.logs import setup_logging
from larkspur.servers.dataroom import build_server
from larkspur.settings import Settings, comma_list

# The headers a web page may send to us (the browser asks us first)
MCP_HEADERS = ["Authorization", "Content-Type", "Mcp-Method", "Mcp-Name", "Mcp-Protocol-Version"]


def create_app(settings: Settings | None = None) -> Starlette:
    """The data room as a web application, not started yet."""
    settings = settings or Settings()
    mcp = build_server(settings)

    @mcp.custom_route("/metrics", methods=["GET"])
    async def metrics(request: Request) -> Response:
        """The counters from Lab 19, in the format Prometheus collects."""
        return Response(generate_latest(), headers={"Content-Type": CONTENT_TYPE_LATEST})

    origins = comma_list(settings.allowed_origins)
    app = mcp.streamable_http_app(
        host=settings.http_host,
        transport_security=TransportSecuritySettings(
            allowed_hosts=comma_list(settings.allowed_hosts),
            allowed_origins=origins,
        ),
    )
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["POST"], allow_headers=MCP_HEADERS)
    return app


def main() -> None:
    settings = Settings()
    setup_logging(settings.log_level)
    uvicorn.run(
        create_app(settings),
        host=settings.http_host,
        port=settings.http_port,
        log_config=None,  # larkspur.logs decides what the log looks like
        access_log=False,  # our middleware already writes one line per request
    )
