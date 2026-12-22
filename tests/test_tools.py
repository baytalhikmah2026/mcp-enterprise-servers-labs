"""The other tools and the prompts do what they promise."""
import pytest
from mcp import MCPError

pytestmark = pytest.mark.anyio


async def test_key_figures_work_out_the_change(client):
    result = await client.call_tool("key_figures", {"company": "halvenwick"})
    revenue = result.structured_content["figures"][0]
    assert revenue["item"] == "Revenue"
    assert revenue["change_from_q2_percent"] == -1.3


async def test_search_pages_never_overlap(client):
    question = {"query": "seal replaced"}
    first = (await client.call_tool("search_documents", question)).structured_content
    second = (
        await client.call_tool("search_documents", question | {"cursor": first["next_cursor"]})
    ).structured_content
    lines = [hit["line"] for hit in first["hits"] + second["hits"]]
    assert len(lines) == len(set(lines)) == 10


async def test_a_note_is_never_overwritten(client, settings):
    note = {"name": "first-look", "text": "Ask about QB-17."}
    assert not (await client.call_tool("write_note", note)).is_error
    assert (await client.call_tool("write_note", note | {"text": "something else"})).is_error
    assert "QB-17" not in (settings.notes_dir / "first-look.enc").read_text(encoding="utf-8")  # locked on disk
    assert (await client.call_tool("read_note", {"name": "first-look"})).content[0].text == "Ask about QB-17."


async def test_indexing_reports_progress(client):
    seen = []

    async def on_progress(progress, total, message):
        seen.append((progress, total))

    await client.call_tool("index_room", {}, progress_callback=on_progress)
    assert seen[-1] == (8, 8)


async def test_unknown_ticket_is_refused(client):
    result = await client.call_tool("job_status", {"job_id": "1234"})
    assert result.is_error


async def test_prompt_refuses_an_unknown_framework(client):
    with pytest.raises(MCPError) as refusal:
        await client.get_prompt("compliance_review", {"document": "shared/brief/deal-brief", "framework": "iso"})
    assert refusal.value.data["allowed"] == ["gdpr", "eu-ai-act", "dora"]


async def test_a_ticket_ends_in_a_result(client):
    ticket = (await client.call_tool("start_indexing", {})).structured_content
    while ticket["status"] == "working":
        ticket = (await client.call_tool("job_status", {"job_id": ticket["job_id"]})).structured_content
    assert ticket["status"] == "completed"
    assert ticket["result"].startswith("indexed 8 documents")
