"""The finance server. Most tests use a stand-in for the database; the ones marked `services` need the real one."""
from datetime import date

import psycopg
import pytest
from mcp import Client

from larkspur.client.agent import result_text
from larkspur.servers.finance import build_server
from larkspur.settings import Settings
from larkspur.stores.finance import FinanceStore

DELIVERY = {"batch": "HV-0398", "country": "Ireland", "delivered_on": date(2026, 5, 19)}


class PaperStore:
    """Answers like the database, from a few rows on paper."""

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_):
        pass

    async def figures(self, side, company, item):
        return [{"period": "2026-Q3", "amount": 248.9, "currency": "USD"}]

    async def batch(self, side, batch):
        self.asked_for = side
        if batch != "HV-0398" or side == "quillon":
            return None
        deliveries = [DELIVERY | {"customer": "A", "pumps": 3}, DELIVERY | {"customer": "B", "pumps": 4}]
        about = {"part": "valve", "supplier": "S", "plant": "North", "status": "in use"}
        return {"batch": batch, "deliveries": deliveries} | about

    async def contacts(self, side, customer):
        return [
            {"person_id": "P-3f9a", "customer": "Norrvik Care Homes", "name": "Femke Oosterdijk",
             "email": "femke.oosterdijk@example.com", "phone": "+47 555 01 423"}
        ]

    async def customer(self, side, name):
        raise psycopg.OperationalError("password=hunter2 was refused")


@pytest.fixture
async def finance(settings: Settings):
    settings.side = "advisor"
    async with Client(build_server(settings, store=PaperStore())) as client:
        yield client


@pytest.mark.anyio
async def test_a_batch_report_adds_up_the_pumps(finance):
    report = await finance.call_tool("batch_report", {"batch": "HV-0398"})
    assert report.structured_content["pumps_delivered"] == 7


@pytest.mark.anyio
@pytest.mark.parametrize("batch", ["HV-9999", "HV-1", "HV-0398 or more"])
async def test_an_unknown_or_odd_batch_is_refused(finance, batch):
    assert (await finance.call_tool("batch_report", {"batch": batch})).is_error


@pytest.mark.anyio
async def test_only_known_items_can_be_asked_for(finance):
    assert not (await finance.call_tool("quarterly_figures", {"company": "quillon", "item": "cash"})).is_error
    assert (await finance.call_tool("quarterly_figures", {"company": "quillon", "item": "salaries"})).is_error


@pytest.mark.anyio
async def test_the_database_s_troubles_stay_inside(finance):
    answer = await finance.call_tool("customer_deliveries", {"customer": "Bellmere"})
    assert answer.is_error
    assert "can't answer right now" in result_text(answer)
    assert "hunter2" not in result_text(answer)


@pytest.mark.services
@pytest.mark.anyio
async def test_the_real_database_only_lets_us_read():
    async with FinanceStore(Settings()) as store:
        assert (await store.batch("advisor", "HV-0417"))["status"] == "recalled"
        assert len(await store.customer("advisor", "O'Hara")) == 2
        with pytest.raises(psycopg.errors.ReadOnlySqlTransaction):
            await store.rows("advisor", "DELETE FROM finance.deliveries")
