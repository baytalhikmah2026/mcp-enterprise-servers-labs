"""Prices: exact, with their age, and without the vendor's key anywhere in sight."""
import logging
from datetime import UTC, datetime, timedelta

import httpx2
import pytest
from mcp import Client
from pydantic import SecretStr, ValidationError
from starlette.testclient import TestClient

from larkspur.client.agent import result_text
from larkspur.mock.market_feed import create_market_feed
from larkspur.servers.market_wire import build_server
from larkspur.stores.market import Market, Quote

KEY = "practice-key-4711"


def quote(minutes_old: int = 15, **changes) -> dict:
    moment = datetime.now(UTC) - timedelta(minutes=minutes_old)
    return {"symbol": "OSTM", "name": "Ostmere Medical", "price": "142.10", "currency": "USD", "shares_millions": "38.5",
            "revenue_millions": "1310.4", "as_of": moment.isoformat()} | changes


@pytest.fixture
def ours(settings):
    settings.market_key = SecretStr(KEY)
    return settings


def market(settings, answer) -> Market:
    """Our side of the line, with a vendor on paper at the other end."""
    return Market(settings, transport=httpx2.MockTransport(answer))


@pytest.mark.anyio
async def test_a_price_arrives_to_the_last_cent(ours):
    wire = market(ours, lambda request: httpx2.Response(200, json=[quote()]))
    async with Client(build_server(ours, market=wire)) as client:
        prices = (await client.call_tool("peer_prices", {})).structured_content["result"]
        multiples = (await client.call_tool("peer_multiples", {})).structured_content
    assert (prices[0]["price"], prices[0]["stale"]) == ("142.10", False)
    assert multiples["peers"][0]["times_revenue"] == multiples["middle"] == "4.17"
    assert multiples["missing"] == ["KSTH", "BRML", "VNTO"]


def test_a_float_is_not_a_price():
    with pytest.raises(ValidationError, match="has to come as text"):
        Quote(**quote(price=142.1))


@pytest.mark.anyio
async def test_when_the_vendor_is_gone_old_prices_say_that_they_are_old(ours):
    answers = [httpx2.Response(200, json=[quote(minutes_old=30)]), httpx2.Response(503)]
    wire = market(ours, lambda request: answers.pop(0))
    assert await wire.refresh() and not await wire.refresh()
    assert wire.stale(wire.quotes[0])


@pytest.mark.anyio
async def test_the_key_goes_to_the_vendor_and_nowhere_else(ours, caplog):
    seen = []

    def talkative(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(401, json={"error": f"the key {request.headers['X-Feed-Key']} is not known here"})

    caplog.set_level(logging.DEBUG)
    async with Client(build_server(ours, market=market(ours, talkative))) as client:
        answer = await client.call_tool("peer_prices", {})
        texts = [result_text(answer), str(await client.list_tools())]
    texts += [caplog.text] + [book.read_text() for book in ours.audit_dir.glob("*.jsonl")]
    assert answer.is_error and seen[0].headers["X-Feed-Key"] == KEY and KEY not in str(seen[0].url)
    assert not [text for text in texts if KEY in text]


def test_the_vendor_wants_a_key(ours):
    feed = TestClient(create_market_feed(ours))
    assert feed.get("/v1/quotes?symbols=OSTM").status_code == 401
    found = feed.get("/v1/quotes?symbols=OSTM,NOPE", headers={"X-Feed-Key": KEY}).json()
    assert [one["symbol"] for one in found] == ["OSTM"] and isinstance(found[0]["price"], str)
