"""Attributes: who somebody is, what the thing is, and what they need it for."""
from pathlib import Path

import pytest
from mcp import Client, MCPError
from mcp.types import PromptReference

from larkspur.client.agent import result_text
from larkspur.security.context import PURPOSE
from larkspur.security.labels import Labels
from larkspur.servers.dataroom import build_server

CONTRACT = "dataroom://halvenwick/contracts/supply-agreement"


@pytest.mark.parametrize("address, place", [
    (CONTRACT, "dataroom://halvenwick/contracts/"),
    ("dataroom://halvenwick/contracts", "dataroom://halvenwick/contracts/"),
    ("dataroom://halvenwick/finance/q3-summary?version=2", "dataroom://halvenwick/"),
    ("dataroom://halvenwick/%63ontracts/supply-agreement", None),
    ("dataroom://quillon/../halvenwick/finance/q3-summary", None),
    ("payroll://everybody", None),
])
def test_every_address_has_one_place(address, place):
    assert Labels(Path("policies")).place_of(address) == place


@pytest.fixture
async def quillon(settings):
    """Ines' view of the data room."""
    ines = settings.model_copy(update={"side": "quillon", "roles": "quillon-staff", "purpose": "", "purposes": ""})
    async with Client(build_server(ines)) as client:
        yield client


@pytest.mark.anyio
async def test_hidden_things_have_no_name(quillon):
    everything = [
        result_text(await quillon.call_tool("list_documents", {})),
        result_text(await quillon.call_tool("search_documents", {"query": "halvenwick recall"})),
        result_text(await quillon.call_tool("read_document", {"document": "quillon/finance/q3-sumary"})),
        str(await quillon.list_resources()),
        str(await quillon.complete(PromptReference(name="compliance_review"), {"name": "document", "value": ""})),
        str(await quillon.get_prompt("diligence_question", {"company": "halvenwick", "topic": "recalls"})),
    ]
    for text in everything:
        assert "supply-agreement" not in text and "halvenwick/finance" not in text


@pytest.mark.anyio
@pytest.mark.parametrize("name", ["supply-agreement", "never-written"])
async def test_a_no_does_not_say_whether_it_exists(quillon, name):
    answer = await quillon.call_tool("read_document", {"document": f"halvenwick/contracts/{name}"})
    assert answer.is_error and result_text(answer).endswith("this belongs to the other side of the deal")


@pytest.mark.anyio
async def test_no_way_around_through_resources(quillon):
    for address in (CONTRACT, CONTRACT.replace("c", "%63"), "dataroom://halvenwick/finance"):
        with pytest.raises(MCPError):
            await quillon.read_resource(address)


@pytest.mark.anyio
async def test_the_purpose_travels_beside_the_arguments(settings):
    async with Client(build_server(settings.model_copy(update={"purpose": ""}))) as client:
        ask = {"document": "halvenwick/contracts/supply-agreement"}
        assert "it needs a purpose" in result_text(await client.call_tool("read_document", ask))
        assert not (await client.call_tool("read_document", ask, meta={PURPOSE: "recall-check"})).is_error
        invented = await client.call_tool("read_document", ask, meta={PURPOSE: "because-i-say-so"})
        assert "you aren't cleared" in result_text(invented)
