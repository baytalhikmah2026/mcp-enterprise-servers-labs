"""larkspur-graph: the MCP server for the supply chain. It follows the lines from supplier to customer, and back.

Run:  uv run larkspur-graph
"""
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from mcp.server import MCPServer
from mcp.server.auth.provider import TokenVerifier
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from neo4j.exceptions import DriverError, Neo4jError
from pydantic import Field

from larkspur import __version__
from larkspur.logs import setup_logging
from larkspur.middleware import record_requests
from larkspur.security.auth import caller_side, token_rules
from larkspur.security.gate import Gate
from larkspur.settings import Settings
from larkspur.stores.graph import GraphStore

log = logging.getLogger(__name__)
READ_ONLY = ToolAnnotations(read_only_hint=True, open_world_hint=False)
Name = Annotated[
    str, Field(min_length=2, max_length=60, description="a supplier, part, product or customer, such as infusion pump")
]


@asynccontextmanager
async def graph_database() -> AsyncIterator[None]:
    """Turns the database's troubles into one plain sentence."""
    try:
        yield
    except (Neo4jError, DriverError) as error:
        log.error("graph: %s: %s", type(error).__name__, error)
        raise ToolError("the supply chain can't be read right now; try again in a moment") from None


def build_server(
    settings: Settings | None = None, verifier: TokenVerifier | None = None, store: GraphStore | None = None
) -> MCPServer:
    """Create the server. Tests bring their own store."""
    settings = settings or Settings()
    store = store or GraphStore(settings)

    @asynccontextmanager
    async def lifespan(server: MCPServer):
        try:
            yield
        finally:
            await store.close()

    mcp = MCPServer(
        "larkspur-graph",
        version=__version__,
        instructions="Who supplies what in Project Larkspur, and where it ends up. Synthetic data only.",
        lifespan=lifespan,
        middleware=[record_requests, Gate(settings, "graph")],
        log_level=None,
        token_verifier=verifier,
        auth=token_rules(settings, "graph:read") if verifier else None,
    )

    async def readable(chains: list[list[str]], name: str) -> list[str]:
        """Chains as people would draw them. If there are none, say which names exist."""
        if not chains:
            known = await store.names(caller_side(settings))
            if name.lower() not in [other.lower() for other in known]:
                raise ToolError(f"there is nothing called {name}. Known names: {', '.join(known)}")
        return [" → ".join(chain) for chain in chains]

    @mcp.tool(annotations=READ_ONLY)
    async def suppliers_of(name: Name) -> list[str]:
        """Every supplier behind a part or a product, also those behind other suppliers' parts."""
        async with graph_database():
            return await readable(await store.suppliers_of(caller_side(settings), name), name)

    @mcp.tool(annotations=READ_ONLY)
    async def what_depends_on(name: Name) -> list[str]:
        """Everything that is hit if a supplier or a part drops out: parts, products and customers."""
        async with graph_database():
            return await readable(await store.depends_on(caller_side(settings), name), name)

    return mcp


def main() -> None:
    settings = Settings()
    setup_logging(settings.log_level)
    build_server(settings).run()  # stdio
