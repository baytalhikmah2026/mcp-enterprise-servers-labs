"""The warehouse: a person agrees, the same order counts once, and nobody gets a pump that isn't there."""
from datetime import UTC, datetime
from uuid import uuid4

import anyio
import pytest
from mcp import Client
from mcp.types import ElicitResult

from larkspur.client.agent import result_text
from larkspur.servers.inventory import build_server
from larkspur.settings import Settings
from larkspur.stores.stock import NotEnough, OtherOrder, StockStore

ORDER = {"item": "infusion-pump", "pieces": 60, "clinic": "Norrvik Care Homes", "order_key": "norrvik-2026-09"}


class PaperStock:
    """One hundred pumps on paper."""

    def __init__(self) -> None:
        self.left, self.orders = 100, {}

    async def free(self, item):
        return self.left

    async def known(self, order):
        old = self.orders.get(order["order_key"])
        if old and old != {name: order[name] for name in old}:
            raise OtherOrder(order["order_key"])
        return datetime(2026, 9, 1, tzinfo=UTC) if old else None

    async def reserve(self, order):
        if await self.known(order):
            return datetime(2026, 9, 1, tzinfo=UTC), False
        if self.left < order["pieces"]:
            raise NotEnough(order["item"])
        self.left -= order["pieces"]
        self.orders[order["order_key"]] = {name: order[name] for name in ("item", "clinic", "pieces")}
        return datetime(2026, 9, 1, tzinfo=UTC), True


@pytest.fixture
def paper(settings):
    settings.side, settings.roles = "halvenwick", "halvenwick-staff"
    return PaperStock()


def client_for(settings, paper, questions: list, says: bool = True) -> Client:
    async def person(context, params) -> ElicitResult:
        questions.append(params.message)
        return ElicitResult(action="accept", content={"approve": True}) if says else ElicitResult(action="decline")

    return Client(build_server(settings, store=paper), elicitation_callback=person)


@pytest.mark.anyio
async def test_the_same_order_twice_counts_once(settings, paper):
    questions = []
    async with client_for(settings, paper, questions) as client:
        first = result_text(await client.call_tool("reserve_stock", ORDER))
        again = result_text(await client.call_tool("reserve_stock", ORDER))
        other = await client.call_tool("reserve_stock", ORDER | {"pieces": 5})
    assert first.startswith("reserved: 60") and again.startswith("already reserved: 60") and paper.left == 40
    assert questions == ["Reserve 60 x infusion-pump for Norrvik Care Homes? 100 are free, then it's 40."]
    assert other.is_error and "a different order" in result_text(other)


@pytest.mark.anyio
async def test_without_a_yes_nothing_moves(settings, paper):
    async with client_for(settings, paper, [], says=False) as client:
        assert "nobody said yes" in result_text(await client.call_tool("reserve_stock", ORDER))
    assert paper.left == 100


@pytest.mark.anyio
async def test_nobody_is_asked_about_something_impossible(settings, paper):
    questions = []
    async with client_for(settings, paper, questions) as client:
        answer = await client.call_tool("reserve_stock", ORDER | {"pieces": 101})
    assert answer.is_error and "aren't that many free" in result_text(answer) and not questions


@pytest.mark.anyio
async def test_an_advisor_looks_and_does_not_touch(settings):
    settings.side, settings.roles = "advisor", "advisor-lead"
    paper = PaperStock()
    async with client_for(settings, paper, []) as client:
        answer = await client.call_tool("reserve_stock", ORDER)
    assert answer.is_error and "your role doesn't include" in result_text(answer) and paper.left == 100


@pytest.mark.anyio
@pytest.mark.services
async def test_eight_at_once_and_only_as_many_yeses_as_there_are_pumps():
    """With the real Postgres and the real vault."""
    store, name, answers = StockStore(Settings()), uuid4().hex[:8], []
    free = await store.free("infusion-pump")
    each = max(1, free // 5)

    async def grab(number: int) -> None:
        order = {"item": "infusion-pump", "clinic": f"Clinic {number}", "pieces": each, "order_key": f"test-{name}-{number}", "who": "test"}
        try:
            answers.append((await store.reserve(order))[1])
        except NotEnough:
            answers.append(False)

    async with anyio.create_task_group() as tasks:
        for number in range(8):
            tasks.start_soon(grab, number)
    assert answers.count(True) == min(8, free // each)
    assert await store.free("infusion-pump") == free - each * answers.count(True)
