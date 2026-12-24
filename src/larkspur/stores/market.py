"""The prices of our peers: fetched on a timer, always the same list, and kept with their date."""
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Annotated, Any

import anyio
import httpx2
from pydantic import AwareDatetime, BaseModel, BeforeValidator, Field, TypeAdapter, ValidationError

from larkspur.settings import Settings, comma_list

log = logging.getLogger(__name__)


def exact(value: Any) -> Any:
    """A float has already lost something on the way, and nobody can tell what. So we don't take one."""
    if isinstance(value, float):
        raise ValueError("a price has to come as text")
    return value


Exact = Annotated[Decimal, BeforeValidator(exact), Field(description="an exact decimal number, written as text")]


class Quote(BaseModel):
    """One company's share price, as the vendor sent it."""

    symbol: str = Field(pattern=r"^[A-Z]{1,6}$")
    name: str
    price: Exact
    currency: str
    shares_millions: Exact
    revenue_millions: Exact
    as_of: AwareDatetime


class Market:
    def __init__(self, settings: Settings, transport: httpx2.AsyncBaseTransport | None = None) -> None:
        self.settings, self.transport = settings, transport
        self.quotes: list[Quote] = []

    async def refresh(self) -> bool:
        """Fetch the whole list. If that doesn't work, we keep the old one. Its date tells everybody how old it is."""
        key = {"X-Feed-Key": self.settings.market_key.get_secret_value()}  # here, and nowhere else
        try:
            async with httpx2.AsyncClient(transport=self.transport, headers=key, timeout=5) as http:
                answer = await http.get(
                    f"{self.settings.market_url}/v1/quotes", params={"symbols": self.settings.market_peers}
                )
            answer.raise_for_status()
            self.quotes = TypeAdapter(list[Quote]).validate_json(answer.content)
        except (httpx2.HTTPError, ValidationError) as error:
            # Only the kind of the trouble. The vendor's own words may contain things that don't belong in our log.
            log.error("the price vendor can't be used right now: %s", type(error).__name__)
            return False
        return True

    @asynccontextmanager
    async def running(self) -> AsyncIterator[None]:
        """Fetch now, and then again and again, whether somebody asks or not."""

        async def clock() -> None:
            while True:
                await anyio.sleep(self.settings.market_seconds)
                await self.refresh()

        await self.refresh()
        async with anyio.create_task_group() as tasks:
            tasks.start_soon(clock)
            yield
            tasks.cancel_scope.cancel()

    def stale(self, quote: Quote) -> bool:
        return datetime.now(UTC) - quote.as_of > timedelta(minutes=self.settings.market_stale_minutes)

    def missing(self) -> list[str]:
        """Peers that we asked for and got no price for."""
        there = {quote.symbol for quote in self.quotes}
        return [symbol for symbol in comma_list(self.settings.market_peers) if symbol not in there]
