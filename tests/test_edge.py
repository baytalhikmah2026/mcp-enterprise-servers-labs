"""The edge: many readings become one line, a dead line loses nothing, and a lost answer doubles nothing."""
import sqlite3
import time
from decimal import Decimal
from functools import partial

import anyio
import httpx2
import pytest
from mcp import Client

from larkspur.client.agent import result_text
from larkspur.edge.diary import Diary
from larkspur.edge.keeper import deliver
from larkspur.edge.line import pass_on
from larkspur.edge.office import create_office
from larkspur.servers.edge import build_server


class BadLine(httpx2.AsyncBaseTransport):
    """A line to the office that can be dead (nothing arrives), or lose the answer (it does arrive!)."""

    def __init__(self, file) -> None:
        self.file, self.trouble = file, ""
        self.office = httpx2.ASGITransport(create_office(file))

    async def handle_async_request(self, request):
        if self.trouble == "dead":
            raise httpx2.ConnectError("no line")
        answer = await self.office.handle_async_request(request)
        if self.trouble == "answer lost":
            raise httpx2.ReadTimeout("no answer")
        return answer


@pytest.fixture
def diary(settings, tmp_path):
    settings.edge_diary = tmp_path / "diary.db"
    diary = Diary(settings.edge_diary)
    for start in (1000, 1010, 1020):
        for second in range(10):
            diary.note(start + second, Decimal("22.0") + second)
        diary.sum_up(start, start + 10)
    return diary


@pytest.fixture
def line(tmp_path):
    return BadLine(tmp_path / "office.db")


def arrived(line) -> list[int]:
    with sqlite3.connect(line.file) as db:
        return [number for (number,) in db.execute("SELECT number FROM summaries ORDER BY rowid")]


def test_ten_readings_become_one_line(diary):
    first = diary.waiting()[0]
    assert (first.number, first.readings) == (1, 10)
    assert (first.lowest, first.average, first.highest) == (22, Decimal("26.5"), 31)
    assert diary.sum_up(5000, 5010) is None  # nothing was read, so nothing is claimed


@pytest.mark.anyio
async def test_a_dead_line_loses_nothing(diary, line):
    async with httpx2.AsyncClient(transport=line, base_url="https://office") as office:
        line.trouble = "dead"
        with pytest.raises(httpx2.ConnectError):
            await deliver(diary, office)
        assert len(diary.waiting()) == 3
        line.trouble = ""
        assert await deliver(diary, office) == 3
    assert arrived(line) == [1, 2, 3] and not diary.waiting()


@pytest.mark.anyio
async def test_a_lost_answer_doubles_nothing(diary, line):
    async with httpx2.AsyncClient(transport=line, base_url="https://office") as office:
        line.trouble = "answer lost"
        with pytest.raises(httpx2.ReadTimeout):
            await deliver(diary, office)
        line.trouble = ""
        await deliver(diary, office)  # number 1 arrives for the second time
    assert arrived(line) == [1, 2, 3]


@pytest.mark.anyio
async def test_the_long_line_only_costs_time(free_tcp_port_factory):
    async def shout(stream):
        async with stream:
            await stream.send((await stream.receive()).upper())

    far, near = free_tcp_port_factory(), free_tcp_port_factory()
    async with anyio.create_task_group() as group:
        for port, answer in ((far, shout), (near, partial(pass_on, "127.0.0.1", far, 0.05))):
            listener = await anyio.create_tcp_listener(local_host="127.0.0.1", local_port=port)
            group.start_soon(listener.serve, answer)
        start = time.perf_counter()
        async with await anyio.connect_tcp("127.0.0.1", near) as call:
            await call.send(b"hello")
            assert await call.receive() == b"HELLO"
        assert time.perf_counter() - start >= 0.2  # hello there and back, then question and answer
        group.cancel_scope.cancel()


@pytest.mark.anyio
async def test_the_server_answers_from_the_diary(settings, diary):
    settings.side, settings.roles = "halvenwick", "halvenwick-staff"
    async with Client(build_server(settings)) as client:
        answer = result_text(await client.call_tool("hall_history", {"hall": "hall-2", "count": 2}))
    assert '"waiting":3' in answer and answer.count('"number"') == 2
