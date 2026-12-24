"""A stand-in for a price vendor: "QuoteHarbour", with invented companies and invented prices, 15 minutes old.

It isn't an MCP server. Whoever wants prices needs a key, and like many old systems it's a little too talkative.
Run:  uv run larkspur-market-feed
"""
import hmac
import logging
import math
import time
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import uvicorn
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from larkspur.logs import setup_logging
from larkspur.settings import Settings

log = logging.getLogger(__name__)
DELAY = 15  # minutes
COMPANIES = {  # symbol: name, usual price, shares in millions, revenue of the last four quarters in millions
    "OSTM": ("Ostmere Medical", "142.10", "38.5", "1310.4"),
    "KSTH": ("Kestrelhove Devices", "57.35", "61.2", "1422.0"),
    "BRML": ("Bramlingen Therapeutics", "88.80", "44.0", "702.6"),
    "VNTO": ("Vantorre Biologics", "23.45", "120.9", "598.3"),
}


def price_at(usual: str, moment: datetime) -> str:
    """The price goes up and down by a few cents. Money is written as text here, exact to the last cent."""
    wave = Decimal(round(math.sin(moment.timestamp() / 600) * 40)) / 100
    return str(Decimal(usual) + wave)


def create_market_feed(settings: Settings) -> Starlette:
    async def quotes(request: Request) -> JSONResponse:
        key = request.headers.get("X-Feed-Key", "")
        if not hmac.compare_digest(key.encode(), settings.market_key.get_secret_value().encode()) or not key:
            return JSONResponse({"error": f"the key {key} is not known here"}, status_code=401)
        wanted = request.query_params.get("symbols", "").split(",")
        log.info("somebody asked for %s", ",".join(wanted))
        moment = datetime.fromtimestamp(time.time(), UTC).replace(microsecond=0) - timedelta(minutes=DELAY)
        return JSONResponse([
            {"symbol": symbol, "name": name, "price": price_at(usual, moment), "currency": "USD",
             "shares_millions": shares, "revenue_millions": revenue, "as_of": moment.isoformat()}
            for symbol, (name, usual, shares, revenue) in COMPANIES.items() if symbol in wanted
        ])

    return Starlette(routes=[Route("/v1/quotes", quotes)])


def main() -> None:
    settings = Settings()
    setup_logging(settings.log_level)
    uvicorn.run(create_market_feed(settings), host=settings.http_host, port=8192, log_config=None, access_log=False)
