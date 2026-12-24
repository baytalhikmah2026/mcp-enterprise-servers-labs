"""larkspur-finance: the MCP server in front of the finance database. It can look things up, and nothing else.

Run:  uv run larkspur-finance        (stdio)
      uv run larkspur-http finance   (on the network, port 8102)
"""
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import date, datetime
from typing import Annotated, Literal

import psycopg
from mcp.server import MCPServer
from mcp.server.auth.provider import TokenVerifier
from mcp.server.caching import CacheHint
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

from larkspur import __version__
from larkspur.cache import HOUR, MINUTE, Cache
from larkspur.logs import setup_logging
from larkspur.middleware import record_requests
from larkspur.schemas import Company
from larkspur.security.auth import caller_side, token_rules
from larkspur.security.gate import Gate
from larkspur.settings import Settings
from larkspur.stores.finance import FinanceStore, NotInTheCopy

log = logging.getLogger(__name__)
READ_ONLY = ToolAnnotations(read_only_hint=True, open_world_hint=False)
Item = Annotated[
    Literal["revenue", "research spending", "operating profit", "cash"], Field(description="which figure to look up")
]
Batch = Annotated[str, Field(pattern=r"^HV-\d{4}$", description="a batch number, for example HV-0398")]


class Row(BaseModel):
    """What every answer can have: a note that it's from the copy."""

    as_of: datetime | None = Field(
        default=None,
        exclude_if=lambda moment: moment is None,  # on normal days, it isn't in the answer at all
        description="only there if our database is down: this comes from its copy in the US, and shows the state of this moment",
    )


class Quarter(Row):
    """One figure in one quarter, in millions."""

    period: str
    amount: float
    currency: str


class Delivery(Row):
    """Pumps that went to one customer."""

    batch: str
    customer: str
    country: str
    pumps: int
    delivered_on: date


class Contact(BaseModel):
    """Whom to call at a customer. Personal data."""

    person_id: str = Field(description="a number that stands for the person; use it instead of the name")
    customer: str
    name: str
    email: str
    phone: str


class BatchReport(Row):
    """A batch of parts, and where the pumps built with it are now."""

    batch: str
    part: str
    supplier: str
    plant: str
    status: str
    deliveries: list[Delivery]
    pumps_delivered: int = Field(description="all deliveries added up")


@asynccontextmanager
async def database() -> AsyncIterator[None]:
    """Turns the database's troubles into one plain sentence. The details belong in the log, not in the answer."""
    try:
        yield
    except NotInTheCopy as error:
        log.error("database: down, and %s", error)
        raise ToolError("the finance database is down, and its copy can't answer this; that doesn't mean that there's nothing") from None
    except psycopg.Error as error:
        log.error("database: %s: %s", type(error).__name__, error)
        raise ToolError("the finance database can't answer right now; try again in a moment") from None


def from_home(answer: list | dict | None) -> bool:
    """Only answers from the database itself go on the shelf. The copy's may be out of date a minute from now."""
    rows = answer if isinstance(answer, list) else [answer or {}]
    return not any(row.get("as_of") for row in rows)


def build_server(
    settings: Settings | None = None, verifier: TokenVerifier | None = None, store: FinanceStore | None = None
) -> MCPServer:
    """Create the server. Tests bring their own store and need no database."""
    settings = settings or Settings()
    store = store or FinanceStore(settings)
    cache = Cache(settings, "finance")

    @asynccontextmanager
    async def lifespan(server: MCPServer):
        async with store:  # opens the connections, and closes them at the end
            yield

    mcp = MCPServer(
        "larkspur-finance",
        version=__version__,
        instructions="Figures and pump deliveries of Project Larkspur, from the finance database. Synthetic data only.",
        lifespan=lifespan,
        middleware=[record_requests, Gate(settings, "finance")],
        log_level=None,
        token_verifier=verifier,
        auth=token_rules(settings, "finance:read") if verifier else None,
        cache_hints={  # for the other shelf, the one at the client's
            "tools/list": CacheHint(ttl_ms=5 * MINUTE * 1000),  # private, too: the list depends on your role
            "resources/read": CacheHint(ttl_ms=10_000),
        },
    )

    @mcp.resource("finance://schema", name="schema", title="Tables of the finance database", mime_type="text/plain")
    async def schema() -> str:
        """Which tables and columns there are, and what they mean."""
        lines, table = [], ""
        async with database():
            for row in await cache.cached("everyone", "tables", seconds=HOUR, fetch=store.tables):
                if row["table_name"] != table:
                    table = row["table_name"]
                    lines.append(f"\n{table}: {row['about_table'] or ''}")
                about = f"  ({row['about_column']})" if row["about_column"] else ""
                lines.append(f"  {row['column_name']} {row['data_type']}{about}")
        return "\n".join(lines).strip()

    @mcp.tool(annotations=READ_ONLY)
    async def quarterly_figures(company: Company, item: Item) -> list[Quarter]:
        """How one figure of a company developed over the last four quarters, oldest first."""
        async with database():
            side = caller_side(settings)
            found = await cache.cached(
                side, "figures", company, item, seconds=10 * MINUTE,
                fetch=lambda: store.figures(side, company, item), keep=from_home,
            )
        log.info("quarterly_figures: %s, %s: %d rows", company, item, len(found))
        return [Quarter(**row) for row in found]

    @mcp.tool(annotations=READ_ONLY)
    async def batch_report(batch: Batch) -> BatchReport:
        """One batch of pump parts: its supplier, its status, and every customer who received pumps built with it."""
        async with database():
            side = caller_side(settings)
            found = await cache.cached(
                side, "batch", batch, seconds=MINUTE, fetch=lambda: store.batch(side, batch), keep=from_home
            )
        if found is None:
            raise ToolError(f"there is no batch {batch}")
        log.info("batch_report: %s: %d deliveries", batch, len(found["deliveries"]))
        return BatchReport(**found, pumps_delivered=sum(row["pumps"] for row in found["deliveries"]))

    @mcp.tool(annotations=READ_ONLY)
    async def customer_deliveries(
        customer: Annotated[str, Field(min_length=3, max_length=60, description="a customer's name, or a part of it")],
    ) -> list[Delivery]:
        """Every delivery of pumps to one customer, oldest first."""
        async with database():
            found = await store.customer(caller_side(settings), customer)
        log.info("customer_deliveries: %d rows", len(found))
        return [Delivery(**row) for row in found]

    @mcp.tool(annotations=READ_ONLY)
    async def customer_contacts(
        customer: Annotated[str, Field(min_length=3, max_length=60, description="a customer's name, or a part of it")],
    ) -> list[Contact]:
        """Whom to call at a customer. How much you see of a person depends on what you need it for."""
        async with database():  # never cached: the cover depends on who is asking
            found = await store.contacts(caller_side(settings), customer)
        log.info("customer_contacts: %d rows", len(found))
        return [Contact(**row) for row in found]

    return mcp


def main() -> None:
    settings = Settings()
    setup_logging(settings.log_level)
    build_server(settings).run()  # stdio
