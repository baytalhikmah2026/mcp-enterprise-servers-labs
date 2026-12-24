"""larkspur-inventory: the MCP server for Halvenwick's warehouse. It looks, it calculates, and it reserves, if a person agrees.

Run:  uv run larkspur-inventory          (stdio)
      uv run larkspur-http inventory     (on the network, port 8115)
"""
import logging
import secrets
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal

import psycopg
from hvac.exceptions import VaultError
from mcp.server import MCPServer
from mcp.server.auth.provider import TokenVerifier
from mcp.server.mcpserver import AcceptedElicitation, Elicit, ElicitationResult, RequestStateSecurity, Resolve
from mcp.server.mcpserver.exceptions import ResourceNotFoundError, ToolError
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field
from requests.exceptions import RequestException

from larkspur import __version__
from larkspur.logs import setup_logging
from larkspur.middleware import record_requests
from larkspur.security.auth import caller_id, need_scope, token_rules
from larkspur.security.gate import Gate
from larkspur.settings import Settings
from larkspur.stores.stock import NotEnough, OtherOrder, StockStore

log = logging.getLogger(__name__)
Item = Annotated[Literal["infusion-pump", "pressure-valve", "tubing-set"], Field(description="what is needed")]
Clinic = Annotated[str, Field(pattern=r"^[A-Za-z][A-Za-z' -]{2,59}$", description="who gets it, for example Norrvik Care Homes")]
Pieces = Annotated[int, Field(ge=1, le=1000, description="how many")]
OrderKey = Annotated[
    str, Field(pattern=r"^[a-z0-9][a-z0-9-]{5,39}$", description="a name for this order; if you try again, use the same one")
]


class Level(BaseModel):
    """One shelf in the warehouse. All the calculating is done."""

    item: str
    about: str
    free: int = Field(description="pieces that nobody has reserved")
    reserved: int
    a_day: Decimal = Field(description="sold per day, on average over 30 days")
    days_left: int = Field(description="how long the free pieces last at this pace")
    lead_days: int = Field(description="how long new ones take to arrive")
    order_now: bool = Field(description="true: they run out before new ones can be here")
    as_of: datetime


class Yes(BaseModel):
    approve: bool = Field(description="yes, reserve it")


@asynccontextmanager
async def warehouse() -> AsyncIterator[None]:
    """Turns what can go wrong into sentences that help."""
    try:
        yield
    except NotEnough:
        raise ToolError("not reserved: there aren't that many free; stock_levels shows how many are") from None
    except OtherOrder:
        raise ToolError("not reserved: this order key belongs to a different order; choose a new one") from None
    except (psycopg.Error, VaultError, RequestException) as error:
        log.error("stock: %s: %s", type(error).__name__, error)
        raise ToolError("the warehouse can't answer right now; try again with the same order key") from None


def build_server(
    settings: Settings | None = None, verifier: TokenVerifier | None = None, store: StockStore | None = None
) -> MCPServer:
    """Create the server. Tests bring their own store."""
    settings = settings or Settings()
    store = store or StockStore(settings)
    key = settings.state_key.get_secret_value() or secrets.token_hex(32)
    mcp = MCPServer(
        "larkspur-inventory",
        version=__version__,
        instructions="Halvenwick's warehouse. Invented data. A person is asked before anything is reserved.",
        middleware=[record_requests, Gate(settings, "inventory")],
        log_level=None,
        token_verifier=verifier,
        auth=token_rules(settings, "inventory:read", "inventory:write") if verifier else None,
        request_state_security=RequestStateSecurity(keys=[key], ttl=settings.answer_minutes * 60),
    )

    @mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
    async def stock_levels() -> list[Level]:
        """What is free in the warehouse, how long it lasts, and what should be ordered now."""
        async with warehouse():
            return [Level(**row) for row in await store.levels()]

    @mcp.resource("stock://levels/{item}", mime_type="application/json")
    async def stock_level(item: str) -> str:
        """One item in the warehouse: what's free, and how long it lasts."""
        async with warehouse():
            rows = await store.levels()
        for row in rows:
            if row["item"] == item:
                return Level(**row).model_dump_json()
        raise ResourceNotFoundError(f"no item called {item!r}; stock_levels shows them all")

    async def ask_a_person(item: Item, pieces: Pieces, clinic: Clinic, order_key: OrderKey) -> Elicit[Yes] | Yes:
        """The question for the person. Nobody is asked twice about the same order, and nobody about an impossible one."""
        need_scope("inventory:write")
        order = {"item": item, "pieces": pieces, "clinic": clinic, "order_key": order_key}
        async with warehouse():
            if await store.known(order):
                return Yes(approve=True)  # somebody has already agreed, and nothing new is going to happen
            free = await store.free(item)
            if free < pieces:
                raise NotEnough(item)
        return Elicit(f"Reserve {pieces} x {item} for {clinic}? {free} are free, then it's {free - pieces}.", Yes)

    @mcp.tool(annotations=ToolAnnotations(read_only_hint=False, idempotent_hint=True, open_world_hint=False))
    async def reserve_stock(
        item: Item, pieces: Pieces, clinic: Clinic, order_key: OrderKey,
        answer: Annotated[ElicitationResult[Yes], Resolve(ask_a_person)],
    ) -> str:
        """Reserve pieces for a clinic. A person is asked first. The same order key again never reserves twice."""
        need_scope("inventory:write")
        if not isinstance(answer, AcceptedElicitation) or not answer.data.approve:
            raise ToolError(f"not reserved: nobody said yes ({answer.action})")
        order = {"item": item, "pieces": pieces, "clinic": clinic, "order_key": order_key, "who": caller_id() or "local"}
        async with warehouse():
            when, new = await store.reserve(order)
        log.info("reserve_stock: %s, %d pieces, %s", item, pieces, "new" if new else "we had this one already")
        return f"{'reserved' if new else 'already reserved'}: {pieces} x {item} for {clinic} ({when:%Y-%m-%d %H:%M:%S})"

    return mcp


def main() -> None:
    settings = Settings()
    setup_logging(settings.log_level)
    build_server(settings).run()  # stdio
