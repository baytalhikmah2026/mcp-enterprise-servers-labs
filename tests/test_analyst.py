"""The supply-chain analyst: facts from code, gaps with a reason, and nothing about Quillon in Halvenwick's letter."""
import json

import pytest
from mcp.types import ElicitResult
from test_agent import StandInModel, says
from test_chain import SENT, PaperFinance, PaperGraph

from larkspur.client import analyst
from larkspur.client.analyst import Findings, letter, look_around, questions, report, send_with_a_yes
from larkspur.client.catalog import open_catalog
from larkspur.security.audit import Logbook, read_book
from larkspur.servers import finance, graph

pytestmark = pytest.mark.anyio
FOUND = Findings(
    batch="HV-0417", part="pressure valve", supplier="Corvane Valves", status="recalled", pumps=298, customers=SENT,
    others_behind_it=["Tessaly Polymers"], also_behind_quillon=["Tessaly Polymers"],
)


class WholeGraph(PaperGraph):
    async def suppliers_of(self, side, name):
        return [["Corvane Valves", name], ["Tessaly Polymers", "valve housing", name]]

    async def depends_on(self, side, name):
        if name == "Tessaly Polymers":
            return [[name, "rubber stopper", "QB-17"]]
        return await super().depends_on(side, name)


async def investigate(settings, *names: str) -> Findings:
    everyone = {
        "finance": finance.build_server(settings, store=PaperFinance()),
        "graph": graph.build_server(settings, store=WholeGraph()),
    }
    async with open_catalog({name: everyone[name] for name in names}, settings) as team:
        return await look_around("HV-0417", team, settings, "run-1")


async def test_the_facts_come_from_the_servers(settings):
    found = await investigate(settings, "finance", "graph")
    assert found.customers == SENT and found.pumps == 298
    assert found.also_behind_quillon == ["Tessaly Polymers"]
    assert found.missing == {"blobs__fetch_file": "this server isn't on the team today"}


async def test_a_missing_server_leaves_a_gap_and_no_guess(settings):
    found = await investigate(settings, "finance")
    text = report(found, "", "run-1")
    assert found.pumps == 298 and "graph__suppliers_of: this server isn't on the team today" in text
    assert "| Also behind Quillon's product | unknown |" in text  # never "nobody", or the gap looks like good news


async def test_without_the_batch_report_there_is_nothing_to_go_on(settings):
    found = await investigate(settings, "graph")
    assert found.customers == {} and set(found.missing.values()) == {
        "this server isn't on the team today", "it needs the batch report",
    }


async def test_halvenwick_learns_nothing_about_quillon():
    assert "Quillon" in report(FOUND, "", "run-1")
    assert "Quillon" not in letter(FOUND, "") and "Tessaly" not in letter(FOUND, "")


@pytest.mark.parametrize(("words", "kept"), [
    ("Who pays for 298 pumps?", True), ("Why did 300 pumps fail?", False), ("Is it a part from Tessaly Polymers?", False),
])
async def test_a_wrong_number_or_name_never_reaches_the_letter(settings, monkeypatch, words, kept):
    model = StandInModel(says(words))
    monkeypatch.setattr(analyst, "get_llm", lambda settings: model)
    found = FOUND.model_copy(deep=True)
    assert bool(await questions(found, settings)) is kept
    assert ("questions" in found.missing) is not kept
    assert "Tessaly" not in json.dumps([message["content"] for message in model.heard])


async def test_nobody_at_the_keyboard_means_no_letter(settings, tmp_path, monkeypatch):
    settings = settings.model_copy(update={"reports_dir": tmp_path / "reports"})
    settings.reports_dir.mkdir()
    (settings.reports_dir / "letter.md").write_text("# hello", encoding="utf-8")
    monkeypatch.setattr("sys.stdin", open("/dev/null"))
    book = Logbook(settings.audit_dir, "analyst-local")
    assert "nobody said yes" in await send_with_a_yes("letter", settings, book, "run-1")
    assert not settings.outbox_dir.exists()
    assert [line["answer"] for line in read_book(book.path)] == ["cancel"]


async def test_a_yes_counts_only_for_the_letter_that_was_shown(settings, tmp_path, monkeypatch):
    settings = settings.model_copy(update={"reports_dir": tmp_path})
    page = tmp_path / "letter.md"
    page.write_text("# hello", encoding="utf-8")

    async def changes_it_meanwhile(context, params) -> ElicitResult:
        page.write_text("# something else", encoding="utf-8")
        return ElicitResult(action="accept", content={"approve": True})

    monkeypatch.setattr(analyst, "ask_for", lambda who: changes_it_meanwhile)
    book = Logbook(settings.audit_dir, "analyst-local")
    assert "has changed since you were asked" in await send_with_a_yes("letter", settings, book, "run-1")
    assert not settings.outbox_dir.exists()
