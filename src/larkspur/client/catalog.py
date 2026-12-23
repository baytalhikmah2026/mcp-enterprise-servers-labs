"""larkspur-catalog: one client for several servers, and one list of everything they can do.

Every server keeps its own connection, its own rights and its own logbook. Only the list is shared.

Run:  uv run larkspur-catalog
      uv run larkspur-catalog larkspur-dataroom,larkspur-finance-http
"""
import logging
import sys
from collections.abc import AsyncIterator, Iterable
from contextlib import asynccontextmanager
from dataclasses import dataclass, field

import anyio
from mcp import Client
from mcp.types import Tool

from larkspur.client.connection import Server, call_tool, connect, load_server
from larkspur.settings import Settings, comma_list

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Entry:
    """One line of the list: a tool, and the server that it belongs to."""

    server: str
    tool: Tool

    @property
    def only_reads(self) -> bool:
        return bool(self.tool.annotations and self.tool.annotations.read_only_hint)


@dataclass
class Catalog:
    """What all connected servers offer to this caller. Never share it between two people: their lists differ."""

    clients: dict[str, Client] = field(default_factory=dict)
    entries: dict[str, Entry] = field(default_factory=dict)  # by the name of the tool
    missing: dict[str, str] = field(default_factory=dict)  # who didn't answer, and why

    def add(self, server: str, client: Client, tools: list[Tool]) -> None:
        self.clients[server] = client
        for tool in tools:
            if tool.name in self.entries:
                log.warning("%s also has a tool called %s; we keep the first one", server, tool.name)
                continue
            self.entries[tool.name] = Entry(server, tool)

    async def call(self, name: str, arguments: dict, seconds: float, meta: dict) -> tuple[str, bool]:
        """Run a tool on the server that it belongs to. Returns its text, and whether it worked."""
        return await call_tool(self.clients[self.entries[name].server], name, arguments, seconds, meta)


def short_name(name: str) -> str:
    """larkspur-finance-http -> finance. However we get there, it's the same server."""
    return name.removeprefix("larkspur-").removesuffix("-http").removesuffix("-cluster")


def load_servers(names: Iterable[str]) -> dict[str, Server]:
    """Several servers from infra/mcp/mcp.json, each under its short name."""
    servers: dict[str, Server] = {}
    for name in names:
        if short_name(name) in servers:
            raise SystemExit(f"{name}: there are two ways to {short_name(name)!r} on the list; choose one")
        servers[short_name(name)] = load_server(name)
    return servers


def why(error: BaseException) -> str:
    """The reason at the bottom, in a few words. Errors from task groups come wrapped in each other."""
    while isinstance(error, BaseExceptionGroup):
        error = error.exceptions[0]
    return f"{type(error).__name__}: {error}"[:120]


@asynccontextmanager
async def open_catalog(servers: dict[str, Server], settings: Settings) -> AsyncIterator[Catalog]:
    """Connect to all servers at the same moment, list their tools, and stay connected until the block ends."""
    catalog, closing = Catalog(), anyio.Event()
    found: dict[str, tuple[Client, list[Tool]]] = {}
    ready = {name: anyio.Event() for name in servers}
    scopes = {name: anyio.CancelScope() for name in servers}

    async def stay_connected(name: str, server: Server) -> None:
        """One task per server. If this one falls over, the others don't notice."""
        with scopes[name]:
            try:
                async with connect(server, settings) as mcp:
                    found[name] = mcp, sorted((await mcp.list_tools()).tools, key=lambda tool: tool.name)
                    ready[name].set()
                    await closing.wait()
            except Exception as error:
                log.warning("%s: %s", name, why(error))
                if not ready[name].is_set():
                    catalog.missing[name] = why(error)
        ready[name].set()

    trouble: Exception | None = None
    async with anyio.create_task_group() as tasks:
        for name, server in servers.items():
            tasks.start_soon(stay_connected, name, server)
        with anyio.move_on_after(settings.catalog_seconds):
            for event in ready.values():
                await event.wait()
        for name in servers:  # in the order of the list, whoever was the quickest
            if name in found:
                catalog.add(name, *found[name])
            elif name not in catalog.missing:
                catalog.missing[name] = f"no answer within {settings.catalog_seconds:g} seconds"
                scopes[name].cancel()
        try:
            yield catalog
        except Exception as error:  # from the code that uses the catalogue: pass it on as it is, not wrapped
            trouble = error
        finally:
            closing.set()
    if trouble:
        raise trouble


async def show(names: list[str], settings: Settings) -> None:
    servers = load_servers(names)
    async with open_catalog(servers, settings) as catalog:
        for name in catalog.clients:
            tools = [entry for entry in catalog.entries.values() if entry.server == name]
            print(f"{name}: {len(tools)} tools")
            for entry in tools:
                print(f"  {'reads ' if entry.only_reads else 'WRITES'}  {entry.tool.name}")
        for name, reason in catalog.missing.items():
            print(f"{name}: not there ({reason})")
        print(f"together: {len(catalog.entries)} tools, {len(catalog.clients)} of {len(servers)} servers")


def main() -> None:
    settings = Settings()
    logging.basicConfig(level=logging.ERROR)
    names = comma_list(sys.argv[1] if len(sys.argv) > 1 else settings.catalog_servers)
    anyio.run(show, names, settings)
