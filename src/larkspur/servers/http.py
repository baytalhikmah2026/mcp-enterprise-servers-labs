"""The data room at a network address: the same server as larkspur-dataroom, for many clients at once.

It speaks MCP over Streamable HTTP: every message is a POST to one address, /mcp.
The line is encrypted, and callers need a certificate from our own CA (mutual TLS)
and a token that says who they are and what they may do.
Run:  uv run larkspur-dataroom-http
"""
import uvicorn
from mcp.server.auth.provider import TokenVerifier
from mcp.server.transport_security import TransportSecuritySettings
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import Response

from larkspur.logs import setup_logging
from larkspur.security.auth import KeycloakVerifier
from larkspur.security.ratelimit import Buckets, RateLimit
from larkspur.security.tls import server_context
from larkspur.servers.dataroom import build_server
from larkspur.settings import Settings, comma_list

# The headers a web page may send to us (the browser asks us first)
MCP_HEADERS = ["Authorization", "Content-Type", "Mcp-Method", "Mcp-Name", "Mcp-Protocol-Version"]


def create_app(settings: Settings | None = None, verifier: TokenVerifier | None = None) -> Starlette:
    """The data room as a web application, not started yet."""
    settings = settings or Settings()
    mcp = build_server(settings, verifier or KeycloakVerifier(settings))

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
    if settings.valkey_url:  # last in the list, so it runs after the sign-in and knows who is calling
        app.user_middleware.append(Middleware(RateLimit, buckets=Buckets(settings)))
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["POST"], allow_headers=MCP_HEADERS)
    return app


def main() -> None:
    settings = Settings()
    setup_logging(settings.log_level)
    tls = server_context(settings)
    uvicorn.run(
        create_app(settings),
        host=settings.http_host,
        port=settings.http_port,
        ssl_context_factory=lambda config, default: tls,
        log_config=None,  # larkspur.logs decides what the log looks like
        access_log=False,  # our middleware already writes one line per request
    )
