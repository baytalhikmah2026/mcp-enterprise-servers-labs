"""The way to one MCP server: where it is, how we sign in, and how we call one of its tools."""
import json
import os
import ssl
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import httpx2
from mcp import Client, RequestTimeoutError, StdioServerParameters
from mcp.client.oauth import ClientCredentialsAuth
from mcp.client.streamable_http import streamable_http_client
from mcp.server import MCPServer
from mcp.types import CallToolResult, TextContent

from larkspur.client.login import browser_auth
from larkspur.client.patient import PatientTransport
from larkspur.client.person import ask_for
from larkspur.network import scopes_for
from larkspur.security.tls import client_context
from larkspur.settings import Settings

# The same server list that the Inspector uses, unless you name another one
MCP_CONFIG = Path(os.environ.get("LARKSPUR_MCP_CONFIG", "infra/mcp/mcp.json"))
# A command to start, a server in this program, an address, or a connection that somebody else has opened
Server = StdioServerParameters | MCPServer | str | Client


def load_server(name: str = "larkspur-dataroom", config: Path = MCP_CONFIG) -> StdioServerParameters | str:
    """How to reach the server called `name`: a command to start, or the address of a running one."""
    servers = json.loads(config.read_text(encoding="utf-8"))["mcpServers"]
    if name not in servers:
        raise SystemExit(f"No server called {name!r} in {config}. Servers listed there: {', '.join(servers)}")
    entry = servers[name]
    if "url" in entry:
        return entry["url"]
    # A started server gets only a few basic variables from us, unless we hand it more. We add our own settings.
    ours = {name: value for name, value in os.environ.items() if name.startswith("LARKSPUR_")}
    return StdioServerParameters(
        command=entry["command"], args=entry.get("args", []), env=ours | entry.get("env", {})
    )


def sign_in(address: str, settings: Settings, tls: ssl.SSLContext) -> httpx2.Auth:
    """Fetches a token from Keycloak when the server asks for one, and a new one when the old one runs out."""
    if settings.login:  # a person, in the browser
        return browser_auth(address, settings, tls)
    return ClientCredentialsAuth(
        address,
        issuer=settings.issuer_url,
        client_id=settings.agent_client_id,
        client_secret=settings.agent_secret.get_secret_value(),
        scopes=scopes_for(settings, address),
        http_client_factory=lambda: httpx2.AsyncClient(verify=tls),
    )


@asynccontextmanager
async def connect(server: Server, settings: Settings | None = None) -> AsyncIterator[Client]:
    """The one place where our programs open a connection to an MCP server."""
    if isinstance(server, Client):
        yield server
        return
    if not isinstance(server, str):
        name = server.name if isinstance(server, MCPServer) else (server.args or [server.command])[-1]
        async with Client(server, elicitation_callback=ask_for(name)) as client:
            yield client
        return
    # An address: over the network, with our certificate and a token
    settings = settings or Settings()
    tls = client_context(settings)
    async with (
        httpx2.AsyncClient(
            transport=PatientTransport(verify=tls),
            auth=sign_in(server, settings, tls),
            timeout=httpx2.Timeout(30.0, read=300.0),  # a job may take minutes, but sends news now and then
        ) as http,
        Client(streamable_http_client(server, http_client=http), elicitation_callback=ask_for(server)) as client,
    ):
        yield client


def result_text(result: CallToolResult) -> str:
    """All the text in a tool result, one block per line."""
    return "\n".join(block.text for block in result.content if isinstance(block, TextContent))


async def call_tool(mcp: Client, name: str, arguments: dict, seconds: float, meta: dict) -> tuple[str, bool]:
    """Run one tool. Returns its text, and whether it worked; a slow tool never holds up the conversation."""
    try:
        result = await mcp.call_tool(name, arguments, read_timeout_seconds=seconds, meta=meta)
    except RequestTimeoutError:
        return f"{name} did not answer within {seconds:g} seconds. Tell the user so in one sentence.", False
    return result_text(result), not result.is_error
