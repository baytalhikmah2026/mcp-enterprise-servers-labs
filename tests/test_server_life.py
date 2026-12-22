"""What happens around the tools: live updates, the log and the metrics."""
import anyio
import pytest
from mcp import Client
from mcp.client.subscriptions import ResourceUpdated
from prometheus_client import REGISTRY

from larkspur.servers.dataroom import REPORTS, build_server

pytestmark = pytest.mark.anyio


async def test_a_saved_document_is_announced(settings):
    live = settings.model_copy(update={"watch_seconds": 0.05})
    address = "dataroom://shared/brief/deal-brief"
    async with Client(build_server(live)) as client:
        async with client.listen(resource_subscriptions=[address]) as events:
            with (live.dataroom_dir / "shared/brief/deal-brief.md").open("a", encoding="utf-8") as brief:
                brief.write("- One more line.\n")
            with anyio.fail_after(5):
                async for event in events:
                    assert event == ResourceUpdated(uri=address)
                    break


async def test_a_deleted_document_leaves_the_search(settings):
    live = settings.model_copy(update={"watch_seconds": 0.05})
    async with Client(build_server(live)) as client:
        (live.dataroom_dir / "halvenwick/plants/maintenance-log.md").unlink()
        with anyio.fail_after(5):
            while len((await client.call_tool("list_documents", {})).structured_content["result"]) == 6:
                await anyio.sleep(0.05)
        hits = (await client.call_tool("search_documents", {"query": "recall"})).structured_content
    assert hits["total"] == 1


async def test_every_call_is_counted_and_logged(client, caplog):
    caplog.set_level("INFO")
    labels = {"tool": "list_documents", "outcome": "ok"}
    before = REGISTRY.get_sample_value("larkspur_tool_calls_total", labels) or 0
    await client.call_tool("list_documents", {}, meta={"com.orrinmoor/run-id": "run-7"})
    assert REGISTRY.get_sample_value("larkspur_tool_calls_total", labels) == before + 1
    lines = [record.fields for record in caplog.records if hasattr(record, "fields")]
    assert any(line["run_id"] == "run-7" and line["tool"] == "list_documents" for line in lines)


async def test_our_own_bug_is_not_called_a_refusal(settings, monkeypatch, caplog):
    caplog.set_level("INFO")
    monkeypatch.setitem(REPORTS, "word_count", lambda text: text.no_such_thing)
    async with Client(build_server(settings)) as client:
        question = {"report": "word_count", "document": "shared/brief/deal-brief"}
        answer = await client.call_tool("document_stats", question)
    assert answer.content[0].text == "Error executing tool document_stats"
    assert "failed" in [record.fields["outcome"] for record in caplog.records if hasattr(record, "fields")]
