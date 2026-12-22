"""larkspur-overview: one tool that answers "tell me about this company" from several sources at once.

Run:  uv run larkspur-overview
"""
import logging
from contextlib import asynccontextmanager
from typing import Annotated, Any

from mcp.server import MCPServer
from mcp.types import ToolAnnotations
from pydantic import Field

from larkspur import __version__
from larkspur.logs import setup_logging
from larkspur.middleware import record_requests
from larkspur.overview import Sources, Topic, overview
from larkspur.schemas import Company
from larkspur.security.auth import caller_side
from larkspur.security.gate import Gate
from larkspur.settings import Settings
from larkspur.stores.files import FileStore
from larkspur.stores.finance import FinanceStore
from larkspur.stores.graph import GraphStore

log = logging.getLogger(__name__)
PRODUCTS = {"halvenwick": "infusion pump", "quillon": "QB-17"}


class OurStores:
    """The sources, read straight from the databases of this module."""

    def __init__(self, settings: Settings) -> None:
        self.finance, self.store, self.graph = FinanceStore(settings), FileStore(settings), GraphStore(settings)
        self.figures = self.finance.figures
        self.batches = self.finance.batches
        self.deliveries_of = self.finance.deliveries_of

    async def files(self, side: str, company: str) -> list[dict]:
        return [card.model_dump() for card in await self.store.list(side) if card.key.startswith(f"{company}/")]

    async def suppliers(self, side: str, company: str) -> list[str]:
        chains = await self.graph.suppliers_of(side, PRODUCTS[company])
        return sorted({chain[0] for chain in chains})

    async def __aenter__(self) -> "OurStores":
        await self.finance.__aenter__()
        return self

    async def __aexit__(self, *problem) -> None:
        await self.finance.__aexit__(*problem)
        await self.graph.close()


def build_server(settings: Settings | None = None, sources: Sources | None = None) -> MCPServer:
    """Create the server. Tests bring their own sources."""
    settings = settings or Settings()
    ours = None if sources else OurStores(settings)

    @asynccontextmanager
    async def lifespan(server: MCPServer):
        if ours is None:
            yield
            return
        async with ours:
            yield

    mcp = MCPServer(
        "larkspur-overview",
        version=__version__,
        instructions="One picture of a company, from several sources. Synthetic data only.",
        lifespan=lifespan,
        middleware=[record_requests, Gate(settings, "overview")],
        log_level=None,
    )

    @mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
    async def company_overview(
        company: Company,
        topics: Annotated[list[Topic], Field(min_length=1, max_length=5, description="only what the question needs")],
    ) -> dict[str, Any]:
        """Facts about a company, from several sources in one go. Ask only for the topics you need."""
        found = await overview(sources or ours, caller_side(settings), company, topics)
        log.info("company_overview: %s: %s", company, ", ".join(topics))
        return found

    return mcp


def main() -> None:
    settings = Settings()
    setup_logging(settings.log_level)
    build_server(settings).run()  # stdio
