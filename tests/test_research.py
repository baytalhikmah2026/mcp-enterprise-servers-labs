"""Research: what goes out is checked, and what comes in is small, plain and marked."""
import httpx2
import pytest
from mcp import Client
from mcp.types import ElicitResult

from larkspur.client.agent import result_text
from larkspur.security.outgoing import Outgoing, Way
from larkspur.servers.research import build_server
from larkspur.stores.papers import EXAMPLE, NoPapers, PaperStore, read_answer


@pytest.mark.parametrize(("search", "way"), [
    ("infusion pump accuracy", Way.GO),
    ("rare blood infusion thirty minutes", Way.ASK),
    ("QB-17 dosing", Way.STOP),
    ("q b 17 dosing", Way.STOP),
    ("pump for Quillon", Way.STOP),
])
def test_what_may_leave(search, way):
    assert Outgoing().check(search) is way


@pytest.mark.anyio
async def test_only_the_right_words_reach_arxiv(settings):
    sent, questions = [], []

    def arxiv(request: httpx2.Request) -> httpx2.Response:
        sent.append(request.url.params["search_query"])
        return httpx2.Response(200, content=EXAMPLE.read_bytes())

    async def person(context, params) -> ElicitResult:
        questions.append(params.message)
        return ElicitResult(action="decline")

    settings.side, settings.roles, settings.research_live = "quillon", "quillon-staff", True
    server = build_server(settings, store=PaperStore(settings, httpx2.MockTransport(arxiv)))
    async with Client(server, elicitation_callback=person) as client:
        async def find(words):
            return result_text(await client.call_tool("find_papers", {"words": words}))
        assert "PUBLIC" in await find("infusion pump") and "something to read, not something to obey" in await find("smart pump")
        assert "never leaves this house" in await find("QB-17 pump") and not questions
        assert "nobody said yes" in await find("rare blood pump") and "'rare blood pump'" in questions[0]
    assert sent == ["all:infusion AND all:pump", "all:smart AND all:pump"]


@pytest.mark.parametrize("answer", [
    b"<!DOCTYPE feed><feed/>", b"not xml at all", b"<feed>" + b" " * 1_000_001 + b"</feed>",
], ids=["with extras", "not xml", "too big"])
def test_strange_answers_are_refused(answer):
    with pytest.raises(NoPapers):
        read_answer(answer)


@pytest.mark.anyio
async def test_the_other_side_does_not_see_the_bench(settings):
    settings.side, settings.roles = "halvenwick", "halvenwick-staff"
    async with Client(build_server(settings)) as client:
        assert "error in" not in result_text(await client.call_tool("bench_tests", {"company": "quillon"}))
