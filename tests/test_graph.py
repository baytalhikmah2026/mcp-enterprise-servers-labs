"""The supply chain, with a graph made of paper."""
import pytest
from mcp import Client

from larkspur.servers.graph import build_server

CHAINS = {
    "advisor": [["Tessaly Polymers", "rubber stopper", "QB-17"], ["Tessaly Polymers", "soft tube", "infusion pump"]],
    "quillon": [["Tessaly Polymers", "rubber stopper", "QB-17"]],
}


class PaperGraph:
    async def depends_on(self, side, name):
        return [chain for chain in CHAINS[side] if chain[0].lower() == name.lower()]

    async def names(self, side):
        return sorted({name for chain in CHAINS[side] for name in chain})

    async def close(self):
        pass


async def ask(settings, side: str, name: str):
    settings.side = side
    async with Client(build_server(settings, store=PaperGraph())) as client:
        return await client.call_tool("what_depends_on", {"name": name})


@pytest.mark.anyio
async def test_chains_are_readable(settings):
    answer = await ask(settings, "quillon", "tessaly polymers")
    assert answer.structured_content["result"] == ["Tessaly Polymers → rubber stopper → QB-17"]


@pytest.mark.anyio
async def test_an_unknown_name_gets_the_known_ones(settings):
    answer = await ask(settings, "quillon", "Tessaly")
    assert answer.is_error
    assert "Tessaly Polymers" in answer.content[0].text
    assert "infusion pump" not in answer.content[0].text  # not even its name
