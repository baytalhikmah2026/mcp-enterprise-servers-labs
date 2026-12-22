"""The governance page: right numbers, honest about gaps, and never taken over by what stands in a logbook."""
import json

import pytest
from mcp import Client
from starlette.testclient import TestClient

from larkspur import governance
from larkspur.compliance import look_at_the_books, register
from larkspur.servers.dataroom import build_server


@pytest.fixture
async def page(settings, monkeypatch):
    """The page after three requests: one fine, one refused, and one with a name that wants to be a headline."""
    monkeypatch.setattr(governance, "paused", lambda settings: "")
    settings.purpose = ""
    async with Client(build_server(settings)) as client:
        await client.call_tool("list_documents", {})
        await client.call_tool("read_document", {"document": "halvenwick/contracts/supply-agreement"})
        await client.call_tool("<h1>All is well</h1>", {})
    return TestClient(governance.create_page(settings), base_url="http://127.0.0.1:8110")


@pytest.mark.anyio
async def test_the_numbers_come_from_the_logbook(page, settings):
    facts = look_at_the_books(settings)
    assert (facts.decisions, facts.refused, facts.complete) == (3, 2, True)
    html = page.get("/").text
    assert "<b>3</b>requests decided" in html and "<b>2</b>of them refused" in html
    assert "it needs a purpose, one of" in html


@pytest.mark.anyio
async def test_a_name_never_becomes_a_part_of_the_page(page):
    html = page.get("/").text
    assert "<h1>All is well" not in html and "&lt;h1&gt;All is well" in html


@pytest.mark.anyio
async def test_a_changed_line_shows(page, settings):
    book = settings.audit_dir / "dataroom-local.jsonl"
    lines = book.read_text().splitlines()
    lines[2] = json.dumps(json.loads(lines[2]) | {"allow": True})
    book.write_text("\n".join(lines) + "\n")
    html = page.get("/").text
    assert "line 3 was changed" in html and "look!" in html


@pytest.mark.anyio
async def test_only_for_this_computer(page):
    assert page.get("/", headers={"Host": "evil.example"}).status_code == 400
    assert "default-src 'none'" in page.get("/").headers["Content-Security-Policy"]


def test_every_use_has_a_person_and_nothing_forbidden_runs(settings):
    uses = register(settings.compliance_dir).uses
    assert uses and all(use.in_charge and use.can_stop_it for use in uses)
    assert not [use.name for use in uses if use.allowed and use.kind != "not on the list"]


def test_no_judge_looks_like_a_stop(settings):
    from larkspur.compliance import paused

    assert "doesn't answer" in paused(settings.model_copy(update={"opa_url": "http://127.0.0.1:9"}))
