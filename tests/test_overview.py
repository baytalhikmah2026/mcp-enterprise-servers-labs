"""The order form, with sources made of paper."""
import pytest
from mcp import Client

from larkspur.overview import Order, overview, schema
from larkspur.servers.overview import build_server


class PaperSources:
    def __init__(self) -> None:
        self.asked = []

    async def figures(self, side, company, item):
        self.asked.append(f"figures {item}")
        return [{"period": "2026-Q3", "amount": 412.0, "currency": "EUR"}]

    async def batches(self, side, company):
        self.asked.append("batches")
        return [{"batch": f"HV-000{i}", "supplier": "Corvane Valves", "status": "in use"} for i in range(5)]

    async def deliveries_of(self, side, batches):
        self.asked.append(f"deliveries of {len(batches)}")
        return [{"batch": batch, "customer": "Bellmere Clinics", "country": "Ireland", "pumps": 1} for batch in batches]

    async def files(self, side, company):
        raise ConnectionError("the store is asleep")

    async def suppliers(self, side, company):
        self.asked.append("suppliers")
        return ["Corvane Valves"]


@pytest.mark.anyio
async def test_only_the_ticked_topics_are_fetched():
    sources = PaperSources()
    assert set(await overview(sources, "advisor", "quillon", ["cash"])) == {"name", "cash"}
    assert sources.asked == ["figures cash"]


@pytest.mark.anyio
async def test_five_batches_need_one_question_for_their_deliveries():
    sources = PaperSources()
    found = await overview(sources, "advisor", "halvenwick", ["batches"])
    assert len(found["batches"]) == 5
    assert sources.asked == ["batches", "deliveries of 5"]


@pytest.mark.anyio
async def test_a_sleeping_source_costs_only_its_own_topic(settings):
    settings.side = "advisor"
    async with Client(build_server(settings, sources=PaperSources())) as client:
        answer = await client.call_tool("company_overview", {"company": "halvenwick", "topics": ["files", "suppliers"]})
    found = answer.structured_content
    assert found["suppliers"] == ["Corvane Valves"]
    assert found["files"] is None and found["not_available"] == ["files"]


@pytest.mark.anyio
async def test_a_question_without_a_bottom_is_refused():
    sources = PaperSources()
    deep = "batches { company { " * 4 + "name" + " } }" * 4
    answer = await schema.execute(f'{{ company(name: "halvenwick") {{ {deep} }} }}', context_value=Order(sources, "advisor"))
    assert answer.errors and not sources.asked
