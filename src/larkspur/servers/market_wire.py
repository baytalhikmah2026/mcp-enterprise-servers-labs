"""larkspur-market-wire: the MCP server for the share prices of comparable companies. It reads. It can't buy or sell.

Run:  uv run larkspur-market-wire       (stdio)
      uv run larkspur-http market-wire   (on the network, port 8113)
"""
from contextlib import asynccontextmanager
from decimal import ROUND_HALF_EVEN, Decimal

from mcp.server import MCPServer
from mcp.server.auth.provider import TokenVerifier
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import AwareDatetime, BaseModel, Field

from larkspur import __version__
from larkspur.logs import setup_logging
from larkspur.middleware import record_requests
from larkspur.security.auth import token_rules
from larkspur.security.gate import Gate
from larkspur.settings import Settings
from larkspur.stores.market import Exact, Market, Quote

READ_ONLY = ToolAnnotations(read_only_hint=True, open_world_hint=False)


class PeerPrice(BaseModel):
    """What one share of a comparable company cost, and when."""

    symbol: str
    name: str
    price: Exact
    currency: str
    as_of: AwareDatetime = Field(description="when this price was true; it's never the price of this second")
    stale: bool = Field(description="true: this price is too old to work with; say so")


class Multiple(BaseModel):
    """How many times its yearly revenue a company is worth on the stock market."""

    symbol: str
    times_revenue: Exact
    stale: bool


class Multiples(BaseModel):
    peers: list[Multiple]
    middle: Exact = Field(description="the median: half of the peers are above it, half below")
    missing: list[str] = Field(description="peers without a price; they are not in the median")


def times_revenue(quote: Quote) -> Decimal:
    """Price times number of shares, divided by the revenue. Rounded once, at the very end."""
    return (quote.price * quote.shares_millions / quote.revenue_millions).quantize(Decimal("0.01"), ROUND_HALF_EVEN)


def median(values: list[Decimal]) -> Decimal:
    ordered, half = sorted(values), len(values) // 2
    middle = ordered[half] if len(ordered) % 2 else (ordered[half - 1] + ordered[half]) / 2
    return middle.quantize(Decimal("0.01"), ROUND_HALF_EVEN)


def build_server(
    settings: Settings | None = None, verifier: TokenVerifier | None = None, market: Market | None = None
) -> MCPServer:
    """Create the server. Tests bring a market of their own."""
    settings = settings or Settings()
    market = market or Market(settings)

    @asynccontextmanager
    async def lifespan(server: MCPServer):
        async with market.running():
            yield

    mcp = MCPServer(
        "larkspur-market-wire",
        version=__version__,
        instructions="Share prices of comparable companies, 15 minutes old. Invented data. It gives no advice.",
        lifespan=lifespan,
        middleware=[record_requests, Gate(settings, "market-wire")],
        log_level=None,
        token_verifier=verifier,
        auth=token_rules(settings, "market-wire:read") if verifier else None,
    )

    def quotes() -> list[Quote]:
        if not market.quotes:
            raise ToolError("there are no prices yet; the price vendor can't be reached, try again in a minute")
        return market.quotes

    @mcp.tool(annotations=READ_ONLY)
    async def peer_prices() -> list[PeerPrice]:
        """The latest share prices of the companies that we compare Quillon and Halvenwick with, each with its date."""
        return [PeerPrice(**quote.model_dump(), stale=market.stale(quote)) for quote in quotes()]

    @mcp.tool(annotations=READ_ONLY)
    async def peer_multiples() -> Multiples:
        """How many times their yearly revenue comparable companies are worth. The numbers are already worked out."""
        peers = [Multiple(symbol=q.symbol, times_revenue=times_revenue(q), stale=market.stale(q)) for q in quotes()]
        return Multiples(peers=peers, middle=median([peer.times_revenue for peer in peers]), missing=market.missing())

    @mcp.resource("market://peers/list", name="peers", title="Which companies we compare with", mime_type="text/plain")
    async def peers() -> str:
        """The fixed list. The vendor always sees all of it, so our questions don't tell it anything."""
        return "\n".join(f"{quote.symbol}  {quote.name}" for quote in market.quotes) or "no prices yet"

    return mcp


def main() -> None:
    settings = Settings()
    setup_logging(settings.log_level)
    build_server(settings).run()  # stdio
