"""Our servers at a network address: the same ones as over stdio, for many clients at once.

They speak MCP over Streamable HTTP: every message is a POST to one address, /mcp.
The line is encrypted, and callers need a certificate from our own CA (mutual TLS)
and a token that says who they are and what they may do.
Run:  uv run larkspur-dataroom-http       (the data room)
      uv run larkspur-http finance        (any other server)
"""
import argparse
from collections.abc import Callable
from importlib import import_module

import uvicorn
from mcp.server import MCPServer
from mcp.server.auth.provider import TokenVerifier
from mcp.server.transport_security import TransportSecuritySettings
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest, start_http_server
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import Response

from larkspur.logs import setup_logging
from larkspur.network import PORTS, for_server
from larkspur.security.auth import KeycloakVerifier
from larkspur.security.ratelimit import Buckets, RateLimit
from larkspur.security.tls import server_context
from larkspur.servers.dataroom import build_server
from larkspur.settings import Settings, comma_list
from larkspur.transport.websocket import websocket_route

# The headers a web page may send to us (the browser asks us first)
MCP_HEADERS = ["Authorization", "Content-Type", "Mcp-Method", "Mcp-Name", "Mcp-Protocol-Version"]


def create_app(
    settings: Settings | None = None, verifier: TokenVerifier | None = None, build: Callable[..., MCPServer] = build_server
) -> Starlette:
    """One of our servers as a web application, not started yet. The data room, unless `build` says otherwise."""
    settings = settings or Settings()
    mcp = build(settings, verifier or KeycloakVerifier(settings))

    @mcp.custom_route("/metrics", methods=["GET"])
    async def metrics(request: Request) -> Response:
        """The counters from Lab 19, in the format Prometheus collects."""
        return Response(generate_latest(), headers={"Content-Type": CONTENT_TYPE_LATEST})

    @mcp.custom_route("/health", methods=["GET"])
    async def health(request: Request) -> Response:
        """For the load balancer: we're awake. Which systems stand behind us is nobody's business."""
        return Response("ok")

    origins = comma_list(settings.allowed_origins)
    app = mcp.streamable_http_app(
        host=settings.http_host,
        transport_security=TransportSecuritySettings(
            allowed_hosts=comma_list(settings.allowed_hosts),
            allowed_origins=origins,
        ),
    )
    if mcp.name == "larkspur-plant-stream":  # the only one that also answers on a WebSocket
        app.router.routes.append(websocket_route(mcp, settings, "plant-stream:read"))
    if settings.valkey_url:  # last in the list, so it runs after the sign-in and knows who is calling
        app.user_middleware.append(Middleware(RateLimit, buckets=Buckets(settings)))
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["POST"], allow_headers=MCP_HEADERS)
    return app


def main(name: str = "dataroom") -> None:
    """Serve one server over HTTPS. Each one lives in a module of the same name in larkspur.servers."""
    settings = for_server(Settings(), name)
    setup_logging(settings.log_level)
    build = import_module(f"larkspur.servers.{name.replace('-', '_')}").build_server
    tls = server_context(settings) if settings.server_tls else None
    if settings.metrics_port:
        start_http_server(settings.metrics_port)
    uvicorn.run(
        create_app(settings, build=build),
        host=settings.http_host,
        port=settings.http_port,
        ssl_context_factory=(lambda config, default: tls) if tls else None,
        log_config=None,  # larkspur.logs decides what the log looks like
        access_log=False,  # our middleware already writes one line per request
        timeout_keep_alive=60,  # seconds without work before we hang up: longer than our own callers wait
        timeout_graceful_shutdown=20,  # finish what we've started, but don't wait forever for open streams
    )


def choose() -> None:
    """The command larkspur-http <server>."""
    parser = argparse.ArgumentParser(description="Serve one of our MCP servers over HTTPS.")
    parser.add_argument("server", choices=PORTS)
    main(parser.parse_args().server)
