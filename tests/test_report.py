"""The evidence report: every number counted, every gap named, and no report from a damaged logbook."""
import pytest
from mcp import Client

from larkspur.client.agent import result_text
from larkspur.report import LOOK, NAMES, BooksNotInOrder, controls, write_report
from larkspur.servers.dataroom import build_server


async def use(settings, **changes):
    async with Client(build_server(settings.model_copy(update=changes))) as client:
        await client.call_tool("list_documents", {})


def statuses(report) -> dict[str, str]:
    return {finding.question: finding.status for finding in report.findings}


def test_every_rule_has_evidence_and_every_evidence_a_rule(settings):
    table = controls(settings.compliance_dir)
    assert {control.evidence for control in table} == set(LOOK)
    assert all(any(control.article(law) for law in NAMES) for control in table)


def test_nothing_happened_means_no_evidence(settings):
    report = write_report("dora", settings)
    assert statuses(report)["Do we know who asked for what?"] == "no evidence"


@pytest.mark.anyio
async def test_a_book_without_a_seal_is_a_gap(settings):
    await use(settings)
    found = {finding.question: finding for finding in write_report("dora", settings).findings}
    records = found["Would we notice if somebody changed the records?"]
    assert records.status == "no evidence" and "2 lines in 1 books" in records.facts


@pytest.mark.anyio
async def test_open_names_need_a_person(settings):
    question = "Do people see less personal data than there is?"
    await use(settings)
    assert statuses(write_report("gdpr", settings))[question] == "evidence found"
    await use(settings, purpose="recall-check")
    assert statuses(write_report("gdpr", settings))[question] == "needs a person"


@pytest.mark.anyio
async def test_no_report_from_a_changed_book(settings):
    await use(settings)
    book = settings.audit_dir / "dataroom-local.jsonl"
    book.write_text(book.read_text().replace('"allow": true', '"allow": false'))
    with pytest.raises(BooksNotInOrder, match="line 1 was changed"):
        write_report("ai-act", settings)
    async with Client(build_server(settings)) as client:
        answer = await client.call_tool("compliance_report", {"framework": "dora"})
    assert answer.is_error and "looked at the logbooks" in result_text(answer)


@pytest.mark.anyio
async def test_only_the_lead_gets_the_report(settings):
    async with Client(build_server(settings)) as client:
        report = await client.call_tool("compliance_report", {"framework": "gdpr"})
        state = await client.read_resource("compliance://audit-log")
    assert len(report.structured_content["findings"]) == 6 and '"decisions"' in state.contents[0].text
    async with Client(build_server(settings.model_copy(update={"roles": "clean-team"}))) as client:
        assert "compliance_report" not in [tool.name for tool in (await client.list_tools()).tools]
        assert (await client.call_tool("compliance_report", {"framework": "gdpr"})).is_error
