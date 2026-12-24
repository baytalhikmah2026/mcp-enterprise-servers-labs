"""When the database is down: what the copy may answer, how the answer says so, and what stays a no."""
from datetime import UTC, date, datetime, timedelta

import psycopg
import pytest
from mcp import Client

from larkspur.client.agent import result_text
from larkspur.servers.finance import build_server
from larkspur.stores.finance import BEAT, CONTACTS, FIGURES, FinanceStore, NotInTheCopy

ROW = {"period": "2026-Q3", "amount": 248.9, "currency": "USD"}


class Paper:
    """One of the two databases, on paper. It counts how often somebody asks."""

    def __init__(self, answer=(), error=None, age=4):
        self.answer, self.error, self.age, self.asked = list(answer), error, age, 0

    async def rows(self, side, *questions):
        self.asked += 1
        if self.error:
            raise self.error
        beat = [{"beat": datetime.now(UTC) - timedelta(seconds=self.age)}]
        return [beat if sql == BEAT else self.answer for sql, *_ in questions]


def store(settings, home, copy) -> FinanceStore:
    made = FinanceStore(settings)
    made.home, made.copy = home, copy
    return made


DOWN = psycopg.OperationalError("connection refused")


@pytest.mark.anyio
async def test_on_a_normal_day_nobody_asks_the_copy(settings):
    copy = Paper([ROW])
    assert await store(settings, Paper([ROW]), copy).rows("advisor", FIGURES) == [ROW]
    assert copy.asked == 0


@pytest.mark.anyio
async def test_the_copy_answers_and_says_so(settings):
    home = Paper(error=DOWN)
    finance = store(settings, home, Paper([ROW]))
    [row] = await finance.rows("advisor", FIGURES)
    assert (datetime.now(UTC) - row["as_of"]).total_seconds() < 10
    await finance.rows("advisor", FIGURES)
    assert home.asked == 1  # the second caller doesn't have to wait until home doesn't answer once more


@pytest.mark.anyio
@pytest.mark.parametrize("error", [
    psycopg.errors.InsufficientPrivilege("you may not"), psycopg.errors.QueryCanceled("too slow"),
], ids=["a no", "too slow"])
async def test_a_no_stays_a_no(settings, error):
    copy = Paper([ROW])
    with pytest.raises(type(error)):
        await store(settings, Paper(error=error), copy).rows("advisor", FIGURES)
    assert copy.asked == 0


@pytest.mark.anyio
async def test_people_are_never_looked_up_in_the_copy(settings):
    copy = Paper([ROW])
    with pytest.raises(psycopg.OperationalError):
        await store(settings, Paper(error=DOWN), copy).rows("advisor", CONTACTS, "Norrvik")
    assert copy.asked == 0


@pytest.mark.anyio
@pytest.mark.parametrize("copy", [Paper([]), Paper([ROW], age=7200)], ids=["nothing in it", "two hours old"])
async def test_an_empty_or_old_copy_isn_t_an_answer(settings, copy):
    with pytest.raises(NotInTheCopy):
        await store(settings, Paper(error=DOWN), copy).rows("quillon", FIGURES)


@pytest.mark.anyio
async def test_the_caller_sees_where_it_comes_from(settings):
    settings.side = "advisor"
    batch = {"batch": "HV-0417", "part": "valve", "supplier": "S", "plant": "North", "status": "recalled"}
    finance = store(settings, Paper(error=DOWN), Paper([batch | {"customer": "A", "country": "Ireland", "pumps": 96, "delivered_on": date(2026, 7, 14)}]))
    finance.__class__ = type("Open", (FinanceStore,), {"__aenter__": lambda self: ready(self), "__aexit__": lambda self, *_: ready(None)})
    async with Client(build_server(settings, store=finance)) as client:
        report = await client.call_tool("batch_report", {"batch": "HV-0417"})
        assert "as_of" in report.structured_content and "as_of" in result_text(report)
        finance.breaker.open_until, finance.home = 0, Paper([ROW])
        figures = await client.call_tool("quarterly_figures", {"company": "halvenwick", "item": "revenue"})
        assert "as_of" not in result_text(figures)  # home again: no note


async def ready(what):
    return what
