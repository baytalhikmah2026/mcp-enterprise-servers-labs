"""larkspur-catalog: one client for several servers, and one list of everything they can do.

Every server keeps its own connection, its own rights and its own logbook. Only the list is shared.
On the list, every tool has its server's name in front: finance__batch_report. The servers never hear of that.

Run:  uv run larkspur-catalog
      uv run larkspur-catalog larkspur-dataroom,larkspur-finance-http
      uv run larkspur-catalog --read graph://supply-chain
"""
import argparse
import logging
import tomllib
from collections.abc import AsyncIterator, Iterable
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from pathlib import Path

import anyio
from mcp import Client, MCPError
from mcp.types import Tool

from larkspur.client.connection import Server, call_tool, connect, load_server
from larkspur.settings import Settings, comma_list

log = logging.getLogger(__name__)
NAMES = Path("infra/mcp/names.toml")  # our second names for tools


@dataclass(frozen=True)
class Entry:
    """One line of the list: a tool, and the server that it belongs to."""

    server: str
    tool: Tool

    @property
    def name(self) -> str:
        return f"{self.server}__{self.tool.name}"

    @property
    def only_reads(self) -> bool:
        return bool(self.tool.annotations and self.tool.annotations.read_only_hint)


class NoSuchTool(LookupError):
    """Nobody on the team has it, or two have it and we don't know which one is meant. The text says what to do."""


@dataclass
class Catalog:
    """What all connected servers offer to this caller. Never share it between two people: their lists differ."""

    clients: dict[str, Client] = field(default_factory=dict)
    entries: dict[str, Entry] = field(default_factory=dict)  # by the full name
    homes: dict[str, str] = field(default_factory=dict)  # finance:// -> finance, for documents and other things
    aliases: dict[str, str] = field(default_factory=dict)  # second name -> full name
    missing: dict[str, str] = field(default_factory=dict)  # who isn't on the team today, and why

    def add(self, server: str, client: Client, tools: list[Tool], schemes: set[str]) -> None:
        """Take a server into the team, unless it claims addresses that already belong to somebody."""
        taken = [f"{scheme}:// ({self.homes[scheme]})" for scheme in sorted(schemes) if scheme in self.homes]
        if taken:
            self.missing[server] = f"it claims addresses of somebody else: {', '.join(taken)}"
            return
        self.homes |= dict.fromkeys(schemes, server)
        self.clients[server] = client
        for tool in tools:
            entry = Entry(server, tool)
            self.entries[entry.name] = entry

    def find(self, name: str) -> Entry:
        """The tool with this full name. A short or a second name is fine, too, as long as it's clear who is meant."""
        if name in self.entries:
            return self.entries[name]
        meant = []
        if "__" not in name:  # a full name means one server. If that one is away, nobody else takes its place
            meant = [entry.name for entry in self.entries.values() if entry.tool.name == name]
        if name in self.aliases and self.aliases[name] not in meant:
            meant.append(self.aliases[name])
        if len(meant) > 1:  # we don't choose. Whoever asks has to say which one they mean
            raise NoSuchTool(f"{name!r} isn't clear: choose {' or '.join(meant)}")
        if not meant or meant[0] not in self.entries:
            raise NoSuchTool(f"there is no tool called {name!r}")
        return self.entries[meant[0]]

    def collisions(self) -> dict[str, list[str]]:
        """Tool names that more than one server uses, and who they are."""
        owners: dict[str, list[str]] = {}
        for entry in self.entries.values():
            owners.setdefault(entry.tool.name, []).append(entry.server)
        return {name: servers for name, servers in owners.items() if len(servers) > 1}

    def chosen(self, wanted: str) -> list[Entry]:
        """The tools on an allow-list, in the order of the catalogue. Only a full name or one of our second names counts."""
        if wanted == "all":
            return list(self.entries.values())
        found = {self.aliases.get(name, name) for name in comma_list(wanted)}
        for name in sorted(found - set(self.entries)):
            log.info("not offered: %s isn't here, or it isn't a full name", name)
        return [entry for name, entry in self.entries.items() if name in found]

    async def call(self, name: str, arguments: dict, seconds: float, meta: dict) -> tuple[str, bool]:
        """Run a tool on the server that it belongs to, under the name that it has there."""
        entry = self.find(name)
        return await call_tool(self.clients[entry.server], entry.tool.name, arguments, seconds, meta)

    async def read(self, address: str, meta: dict) -> str:
        """Read a document or another thing. The first part of its address says who has it."""
        scheme = address.split("://")[0]
        if scheme not in self.homes:
            raise NoSuchTool(f"nobody on the team has {scheme}:// addresses")
        answer = await self.clients[self.homes[scheme]].read_resource(address, meta=meta)
        return "\n".join(part.text for part in answer.contents if hasattr(part, "text"))


async def schemes_of(mcp: Client) -> set[str]:
    """The first parts of all addresses on this server: dataroom, s3, plant and so on."""
    try:
        things = [str(thing.uri) for thing in (await mcp.list_resources()).resources]
        things += [pattern.uri_template for pattern in (await mcp.list_resource_templates()).resource_templates]
    except MCPError:  # this server only has tools
        return set()
    return {address.split("://")[0] for address in things}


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
    catalog = Catalog(aliases=tomllib.loads(NAMES.read_text(encoding="utf-8"))["aliases"])
    closing = anyio.Event()
    found: dict[str, tuple[Client, list[Tool], set[str]]] = {}
    ready = {name: anyio.Event() for name in servers}
    scopes = {name: anyio.CancelScope() for name in servers}

    async def stay_connected(name: str, server: Server) -> None:
        """One task per server. If this one falls over, the others don't notice."""
        with scopes[name]:
            try:
                async with connect(server, settings) as mcp:
                    tools = sorted((await mcp.list_tools()).tools, key=lambda tool: tool.name)
                    found[name] = mcp, tools, await schemes_of(mcp)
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


async def show(names: list[str], settings: Settings, address: str | None) -> None:
    servers = load_servers(names)
    async with open_catalog(servers, settings) as catalog:
        if address:
            try:
                print(await catalog.read(address, {}))
            except NoSuchTool as reason:
                print(reason)
            return
        for name in catalog.clients:
            tools = [entry for entry in catalog.entries.values() if entry.server == name]
            print(f"{name}: {len(tools)} tools")
            for entry in tools:
                print(f"  {'reads ' if entry.only_reads else 'WRITES'}  {entry.name}")
        for name, reason in catalog.missing.items():
            print(f"{name}: not there ({reason})")
        for tool, owners in catalog.collisions().items():
            print(f"careful: {' and '.join(owners)} both have a tool called {tool}")
        print(f"together: {len(catalog.entries)} tools, {len(catalog.clients)} of {len(servers)} servers")


def main() -> None:
    settings = Settings()
    logging.basicConfig(level=logging.ERROR)
    parser = argparse.ArgumentParser(description="Everything that our servers can do, on one list.")
    parser.add_argument("servers", nargs="?", default=settings.catalog_servers, help="names from mcp.json, with commas")
    parser.add_argument("--read", metavar="ADDRESS", help="read a document from whichever server has it")
    args = parser.parse_args()
    anyio.run(show, comma_list(args.servers), settings, args.read)
