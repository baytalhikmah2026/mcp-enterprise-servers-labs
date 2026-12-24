"""The analyst for the final question: a no stays a no, trouble gets one more try, and nothing is guessed."""
import pytest
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from larkspur.client.catalog import open_catalog
from larkspur.client.merger import Finding, Question, ask, in_words, work_out

pytestmark = pytest.mark.anyio


def practice_server() -> tuple[MCPServer, list[str]]:
    mcp, calls = MCPServer("desk"), []

    @mcp.tool()
    async def sealed() -> str:
        calls.append("sealed")
        raise ToolError("this is sealed")

    @mcp.tool()
    async def sleepy() -> str:
        calls.append("sleepy")
        if calls.count("sleepy") == 1:
            raise ToolError("the database can't answer right now; try again in a moment")
        return "awake"

    @mcp.tool()
    async def broken() -> str:
        calls.append("broken")
        raise ToolError("the finance database is down, and its copy can't answer this")

    return mcp, calls


async def test_every_way_to_end(settings):
    server, calls = practice_server()
    async with open_catalog({"desk": server}, settings) as team:
        states = {}
        for tool in ("desk__sealed", "desk__sleepy", "desk__broken", "desk__nothing", "elsewhere__tool"):
            finding = await ask(Question(id="q", tool=tool), team, settings, "run", pause=0)
            states[tool] = finding.state
    assert states == {"desk__sealed": "denied", "desk__sleepy": "answered", "desk__broken": "failed",
                      "desk__nothing": "missing", "elsewhere__tool": "missing"}
    assert calls == ["sealed", "sleepy", "sleepy", "broken", "broken"]  # nobody knocks twice at a closed door


def answered(name: str, answer: dict) -> Finding:
    return Finding(id=name, tool="t", arguments={}, state="answered", answer=answer)


def quarters(*amounts: float) -> dict:
    return {"result": [{"period": str(number), "amount": amount, "currency": "EUR"} for number, amount in enumerate(amounts)]}


def test_code_works_out_the_numbers():
    found = {"quillon-revenue": answered("quillon-revenue", quarters(100, 110, 120, 200)),
             "quillon-profit": answered("quillon-profit", quarters(10, 10, 10, 30)),
             "quillon-cash": answered("quillon-cash", quarters(50.1, 40, 30, 20.0))}
    facts = {fact.name: fact.value for fact in work_out(found)}
    assert facts == {"quillon: revenue in a year": "530", "quillon: margin in the first quarter": "10.0",
                     "quillon: margin in the last quarter": "15.0", "quillon: change in cash": "-30.1"}


def test_who_may_leave_and_what_a_person_has_to_read():
    exits = {"found": [
        {"quote": "4. Change of control If Halvenwick gets a new owner, Lindholt Springs may end this agreement with 60 days' notice."},
        {"quote": "2. Change of control If Halvenwick is sold, Norrvik may leave this agreement at once, without any notice."},
        {"quote": "The agreement ends when the drug is approved. A change of control has no effect on it."},
    ], "for_a_person": ["halvenwick/contracts/lease.pdf, page 2: no text layer on this page, probably a scan"]}
    document = {"result": "If Halvenwick is sold, Tessaly may end this\nagreement with ninety days' notice."}  # one long text, not a list
    facts = {fact.name: fact.value for fact in work_out({"exits": answered("exits", exits), "tessaly": answered("tessaly", document)})}
    assert facts == {"may leave: Lindholt Springs": "60", "may leave: Norrvik": "0", "may leave: Tessaly": "90",
                     "for a person": "halvenwick/contracts/lease.pdf, page 2"}


def test_without_answers_there_are_no_facts():
    assert work_out({"market": Finding(id="market", tool="t", arguments={}, state="failed", reason="no answer")}) == []


async def test_an_invented_number_keeps_the_whole_text_out(settings, monkeypatch):
    class Model:
        async def chat(self, **_):
            message = type("Message", (), {"content": "The margin will be 40 percent."})
            return type("Answer", (), {"message": message})

    monkeypatch.setattr("larkspur.client.merger.get_llm", lambda _: Model())
    facts = work_out({"quillon-cash": answered("quillon-cash", quarters(50, 40, 30, 20))})
    assert "isn't ours: 40" in await in_words(facts, settings)
