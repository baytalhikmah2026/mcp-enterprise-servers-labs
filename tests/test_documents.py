"""The data room shows the right documents, and only those."""
import pytest
from mcp import MCPError
from mcp.types import ResourceTemplateReference

from larkspur.security.paths import OutsideDataRoom, safe_path

pytestmark = pytest.mark.anyio
Q3 = "quillon/finance/q3-summary"


async def read(client, **arguments):
    result = await client.call_tool("read_document", arguments)
    return result.is_error, result.content[0].text


async def test_lists_every_document(client):
    result = await client.call_tool("list_documents", {})
    assert len(result.structured_content["result"]) == 8


async def test_reads_a_document(client):
    refused, text = await read(client, document=Q3)
    assert not refused
    assert "Revenue grew 6.1%" in text


async def test_misspelt_name_gets_a_hint(client):
    refused, text = await read(client, document="quillon/finance/q3-sumary")
    assert refused
    assert f"did you mean '{Q3}'?" in text


async def test_long_document_comes_in_parts(client):
    refused, text = await read(client, document="halvenwick/plants/maintenance-log", part=2)
    assert not refused
    assert "[part 2 of 7, read on with part=3;" in text


@pytest.mark.parametrize("path", ["../secrets.md", "quillon/../../secrets.md"])
def test_nothing_outside_the_room(settings, path):
    with pytest.raises(OutsideDataRoom):
        safe_path(settings.dataroom_dir.resolve(), path)


async def test_address_versions(client):
    first = (await client.read_resource(f"dataroom://{Q3}")).contents[0].text
    second = (await client.read_resource(f"dataroom://{Q3}?version=2")).contents[0].text
    assert first.startswith("# Quillon")
    assert second.startswith(f"> Source: {Q3} | 90 words")


async def test_unknown_address_is_refused(client):
    with pytest.raises(MCPError) as refusal:
        await client.read_resource("dataroom://quillon/legal/contracts")
    assert refusal.value.code == -32602


async def test_section_index_and_suggestions(client):
    index = (await client.read_resource("dataroom://halvenwick/plants")).contents[0].text
    assert "| halvenwick/plants/plant-overview |" in index
    address = ResourceTemplateReference(type="ref/resource", uri="dataroom://{company}/{section}/{doc}{?version}")
    answer = await client.complete(ref=address, argument={"name": "company", "value": "q"})
    assert answer.completion.values == ["quillon"]
